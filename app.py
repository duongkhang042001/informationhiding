from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
import cv2
from PIL import Image
import io
import base64
from typing import Optional
import json
import uvicorn
import hashlib
import os
from collections import Counter
from pvd_lib import embed_message, extract_message
from pvd_lib_custom import embed_message_custom, extract_message_custom
from encryption_utils import message_encryption


def ensure_json_safe(obj):
    """
    Recursively ensure all numeric values in an object are JSON-safe
    """
    if isinstance(obj, dict):
        return {k: ensure_json_safe(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [ensure_json_safe(item) for item in obj]
    elif isinstance(obj, (int, np.integer)):
        return int(obj)
    elif isinstance(obj, (float, np.floating)):
        if np.isfinite(obj):
            return float(obj)
        else:
            return 0.0
    else:
        return obj

app = FastAPI(
    title="PVD Steganography API",
    description="API for hiding and extracting secret messages in images using Pixel Value Differencing (PVD)",
    version="1.0.0"
)

# Add CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def load_image_from_upload(uploaded_file: UploadFile) -> np.ndarray:
    """
    Load and convert uploaded file to numpy RGB array
    """
    try:
        # Read file content
        content = uploaded_file.file.read()
        
        # Open image using PIL
        image = Image.open(io.BytesIO(content))
        
        # Convert to RGB if not already
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Convert to numpy array
        image_array = np.array(image)
        return image_array
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error loading image: {str(e)}")


def image_to_bytes(image_array: np.ndarray) -> bytes:
    """
    Convert numpy image array to bytes for download
    """
    try:
        # Convert to PIL Image
        pil_image = Image.fromarray(image_array.astype(np.uint8))
        
        # Save to bytes buffer
        img_buffer = io.BytesIO()
        pil_image.save(img_buffer, format='PNG')
        img_buffer.seek(0)
        
        return img_buffer.getvalue()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error converting image: {str(e)}")


def calculate_image_stats(original: np.ndarray, stego: np.ndarray) -> dict:
    """
    Calculate and return image statistics
    """
    try:
        # Calculate MSE (Mean Square Error)
        mse = np.mean((original.astype(float) - stego.astype(float)) ** 2)
        
        # Calculate PSNR (Peak Signal-to-Noise Ratio)
        if mse == 0:
            psnr = 100.0  # Use a high but finite value instead of infinity
        else:
            psnr = 20 * np.log10(255.0 / np.sqrt(mse))
            # Ensure PSNR is not infinity or NaN
            if not np.isfinite(psnr):
                psnr = 100.0
        
        # Calculate percentage of pixels changed
        diff_mask = np.any(original != stego, axis=2)
        pixels_changed = np.sum(diff_mask)
        total_pixels = original.shape[0] * original.shape[1]
        change_percentage = (pixels_changed / total_pixels) * 100
        
        # Ensure all values are JSON-safe
        def make_json_safe(value):
            if isinstance(value, (int, np.integer)):
                return int(value)
            elif isinstance(value, (float, np.floating)):
                if np.isfinite(value):
                    return round(float(value), 2)
                else:
                    return 0.0
            else:
                return value
        
        return {
            "mse": make_json_safe(mse),
            "psnr": make_json_safe(psnr),
            "pixels_changed_percentage": make_json_safe(change_percentage),
            "total_pixels": int(total_pixels),
            "changed_pixels": int(pixels_changed)
        }
    except Exception as e:
        return {
            "error": f"Error calculating stats: {str(e)}"
        }


@app.get("/")
async def root():
    """
    Root endpoint with API information
    """
    return {
        "message": "PVD Steganography API",
        "version": "1.0.0",
        "endpoints": {
            "/encode": "Hide secret message in image",
            "/decode": "Extract hidden message from stego image",
            "/analyze": "Analyze image for steganography detection",
            "/docs": "API documentation"
        }
    }


@app.post("/encode")
async def encode_message_api(
    image: UploadFile = File(..., description="Original image file (PNG, JPG, JPEG, BMP)"),
    message: str = Form(..., description="Secret message to hide"),
    algorithm: str = Form("standard", description="Algorithm: 'standard' or 'custom'"),
    encrypt_key: Optional[str] = Form("", description="EncryptKey for message encryption before steganography"),
    password: Optional[str] = Form("", description="Optional password for additional PVD encryption")
):
    """
    Hide a secret message in an image using PVD steganography with optional message encryption
    
    Flow: Message → Encrypt with EncryptKey → Hide in image with PVD
    
    - **image**: Upload the original image file
    - **message**: The secret message to hide
    - **algorithm**: Choose 'standard' for PVD Chuẩn or 'custom' for PVD Tùy chỉnh
    - **encrypt_key**: EncryptKey for encrypting message before steganography (recommended)
    - **password**: Optional additional password for PVD-level encryption
    
    Returns the stego image with hidden message and statistics
    """
    # Validate inputs
    if not message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    if algorithm not in ["standard", "custom"]:
        raise HTTPException(status_code=400, detail="Algorithm must be 'standard' or 'custom'")
    
    # Check file type
    allowed_types = ["image/jpeg", "image/jpg", "image/png", "image/bmp"]
    if image.content_type not in allowed_types:
        raise HTTPException(
            status_code=400, 
            detail=f"File type {image.content_type} not supported. Use PNG, JPG, JPEG, or BMP"
        )
    
    try:
        # Load original image
        original_image = load_image_from_upload(image)
        
        # Step 1: Encrypt message with EncryptKey if provided
        processed_message = message
        if encrypt_key and encrypt_key.strip():
            processed_message = message_encryption.encrypt_message(message, encrypt_key.strip())
        
        # Step 2: Embed encrypted message using selected PVD algorithm
        if algorithm == "standard":
            stego_image = embed_message(original_image, processed_message, password or "")
        else:  # custom
            stego_image = embed_message_custom(original_image, processed_message, password or "")
        
        # Calculate statistics
        stats = calculate_image_stats(original_image, stego_image)
        
        # Convert stego image to bytes
        stego_bytes = image_to_bytes(stego_image)
        
        # Encode to base64 for JSON response
        stego_base64 = base64.b64encode(stego_bytes).decode('utf-8')
        
        response_data = {
            "success": True,
            "message": "Message embedded successfully",
            "algorithm_used": "PVD Chuẩn" if algorithm == "standard" else "PVD Tùy chỉnh",
            "encrypt_key_used": bool(encrypt_key and encrypt_key.strip()),
            "password_protected": bool(password and password.strip()),
            "message_length": len(message),
            "encrypted_message_length": len(processed_message) if encrypt_key and encrypt_key.strip() else None,
            "original_image_shape": {
                "width": int(original_image.shape[1]),
                "height": int(original_image.shape[0]),
                "channels": int(original_image.shape[2])
            },
            "statistics": stats,
            "stego_image_base64": stego_base64
        }
        
        return ensure_json_safe(response_data)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during encoding: {str(e)}")


@app.post("/encode/download")
async def encode_and_download(
    image: UploadFile = File(..., description="Original image file"),
    message: str = Form(..., description="Secret message to hide"),
    algorithm: str = Form("standard", description="Algorithm: 'standard' or 'custom'"),
    encrypt_key: Optional[str] = Form("", description="EncryptKey for message encryption"),
    password: Optional[str] = Form("", description="Optional password for additional PVD encryption")
):
    """
    Hide a secret message and return the stego image file for download
    """
    # Validate inputs
    if not message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    if algorithm not in ["standard", "custom"]:
        raise HTTPException(status_code=400, detail="Algorithm must be 'standard' or 'custom'")
    
    try:
        # Load original image
        original_image = load_image_from_upload(image)
        
        # Step 1: Encrypt message with EncryptKey if provided
        processed_message = message
        if encrypt_key and encrypt_key.strip():
            processed_message = message_encryption.encrypt_message(message, encrypt_key.strip())
        
        # Step 2: Embed encrypted message using selected PVD algorithm
        if algorithm == "standard":
            stego_image = embed_message(original_image, processed_message, password or "")
        else:  # custom
            stego_image = embed_message_custom(original_image, processed_message, password or "")
        
        # Convert to bytes
        stego_bytes = image_to_bytes(stego_image)
        
        # Return as downloadable file
        return StreamingResponse(
            io.BytesIO(stego_bytes),
            media_type="image/png",
            headers={"Content-Disposition": "attachment; filename=stego_image.png"}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during encoding: {str(e)}")


@app.post("/decode")
async def decode_message_api(
    stego_image: UploadFile = File(..., description="Stego image file containing hidden message"),
    algorithm: str = Form("standard", description="Algorithm used for encoding: 'standard' or 'custom'"),
    encrypt_key: Optional[str] = Form("", description="EncryptKey used for encryption (must match encoding key)"),
    password: Optional[str] = Form("", description="Password used for PVD encryption (if any)")
):
    """
    Extract hidden message from a stego image
    
    Flow: Extract from image with PVD → Decrypt with EncryptKey → Original message
    
    - **stego_image**: Upload the stego image file containing hidden message
    - **algorithm**: Must match the algorithm used for encoding ('standard' or 'custom')
    - **encrypt_key**: Must match the EncryptKey used for encoding (if any)
    - **password**: Must match the password used for PVD encoding (if any)
    
    Returns the extracted and decrypted secret message
    """
    # Validate inputs
    if algorithm not in ["standard", "custom"]:
        raise HTTPException(status_code=400, detail="Algorithm must be 'standard' or 'custom'")
    
    # Check file type
    allowed_types = ["image/jpeg", "image/jpg", "image/png", "image/bmp"]
    if stego_image.content_type not in allowed_types:
        raise HTTPException(
            status_code=400, 
            detail=f"File type {stego_image.content_type} not supported. Use PNG, JPG, JPEG, or BMP"
        )
    
    try:
        # Load stego image
        stego_image_array = load_image_from_upload(stego_image)
        
        # Step 1: Extract message using selected PVD algorithm
        if algorithm == "standard":
            extracted_data = extract_message(stego_image_array, password or "")
        else:  # custom
            extracted_data = extract_message_custom(stego_image_array, password or "")
        
        if extracted_data:
            # Step 2: Decrypt message with EncryptKey if provided
            final_message = extracted_data
            decryption_applied = False
            
            if encrypt_key and encrypt_key.strip():
                try:
                    # Check if the extracted data appears to be encrypted
                    if message_encryption.is_encrypted_data(extracted_data):
                        final_message = message_encryption.decrypt_message(extracted_data, encrypt_key.strip())
                        decryption_applied = True
                    else:
                        # Data doesn't look encrypted, but user provided a key
                        # This might indicate wrong key or the data wasn't encrypted
                        return ensure_json_safe({
                            "success": False,
                            "message": "Decryption failed",
                            "error": "The extracted data doesn't appear to be encrypted, but an EncryptKey was provided. Make sure you're using the correct key or that the message was encrypted during encoding.",
                            "algorithm_used": "PVD Chuẩn" if algorithm == "standard" else "PVD Tùy chỉnh",
                            "encrypt_key_used": True,
                            "password_protected": bool(password and password.strip())
                        })
                except ValueError as e:
                    return ensure_json_safe({
                        "success": False,
                        "message": "Decryption failed",
                        "error": str(e),
                        "algorithm_used": "PVD Chuẩn" if algorithm == "standard" else "PVD Tùy chỉnh",
                        "encrypt_key_used": True,
                        "password_protected": bool(password and password.strip())
                    })
            
            return ensure_json_safe({
                "success": True,
                "message": "Message extracted successfully",
                "algorithm_used": "PVD Chuẩn" if algorithm == "standard" else "PVD Tùy chỉnh",
                "encrypt_key_used": bool(encrypt_key and encrypt_key.strip()),
                "decryption_applied": decryption_applied,
                "password_protected": bool(password and password.strip()),
                "extracted_message": final_message,
                "message_length": len(final_message),
                "word_count": len(final_message.split()),
                "raw_extracted_length": len(extracted_data),
                "stego_image_shape": {
                    "width": int(stego_image_array.shape[1]),
                    "height": int(stego_image_array.shape[0]),
                    "channels": int(stego_image_array.shape[2])
                }
            })
        else:
            return ensure_json_safe({
                "success": False,
                "message": "No hidden message found",
                "error": "Image may not contain hidden message, or wrong algorithm/password was used",
                "algorithm_used": "PVD Chuẩn" if algorithm == "standard" else "PVD Tùy chỉnh",
                "encrypt_key_used": bool(encrypt_key and encrypt_key.strip()),
                "password_protected": bool(password and password.strip())
            })
            
    except Exception as e:
        error_msg = str(e)
        if "password" in error_msg.lower() or "decryption" in error_msg.lower() or "encrypt" in error_msg.lower():
            raise HTTPException(
                status_code=401, 
                detail=f"Authentication error: {error_msg}. Make sure you're using the correct EncryptKey and/or password."
            )
        else:
            raise HTTPException(status_code=500, detail=f"Error during decoding: {error_msg}")


@app.get("/algorithms")
async def get_algorithms():
    """
    Get information about available PVD algorithms
    """
    return {
        "algorithms": {
            "standard": {
                "name": "PVD Chuẩn",
                "description": "Standard PVD with traditional range table",
                "ranges": "0-7 (3 bits), 8-15 (3 bits), 16-31 (4 bits), 32-63 (5 bits), 64-127 (6 bits), 128-255 (7 bits)",
                "channel_order": "RGB"
            },
            "custom": {
                "name": "PVD Tùy chỉnh", 
                "description": "Custom PVD with alternative range table",
                "ranges": "0-3 (2 bits), 4-11 (3 bits), 12-23 (4 bits), 24-47 (5 bits), 48-95 (6 bits), 96-191 (7 bits), 192-255 (8 bits)",
                "channel_order": "BGR"
            }
        }
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    return {"status": "healthy", "service": "PVD Steganography API"}


def calculate_rgb_histogram(image_array: np.ndarray) -> dict:
    """
    Tính toán histogram RGB cho ảnh
    """
    try:
        # Tách các channel RGB
        r_channel = image_array[:, :, 0].flatten()
        g_channel = image_array[:, :, 1].flatten()
        b_channel = image_array[:, :, 2].flatten()
        
        # Tính histogram cho mỗi channel (0-255, chia thành 32 bins)
        bins = np.linspace(0, 255, 33)
        r_hist, _ = np.histogram(r_channel, bins=bins)
        g_hist, _ = np.histogram(g_channel, bins=bins)
        b_hist, _ = np.histogram(b_channel, bins=bins)
        
        # Convert to list for JSON serialization
        return {
            "red": r_hist.tolist(),
            "green": g_hist.tolist(),
            "blue": b_hist.tolist(),
            "bins": bins[:-1].tolist()  # Remove last bin
        }
    except Exception as e:
        return {"error": f"Error calculating histogram: {str(e)}"}


def analyze_pixel_matrix(image_array: np.ndarray, sample_size: int = 20) -> dict:
    """
    Analyze pixel matrix (sampling)
    """
    try:
        height, width = image_array.shape[:2]
        
        # Sample matrix from top-left corner
        sample_height = min(sample_size, height)
        sample_width = min(sample_size, width)
        
        # Take red channel for matrix display (grayscale)
        sample_matrix = image_array[:sample_height, :sample_width, 0]
        
        return {
            "matrix": sample_matrix.tolist(),
            "sample_size": {
                "height": sample_height,
                "width": sample_width
            },
            "full_size": {
                "height": height,
                "width": width
            }
        }
    except Exception as e:
        return {"error": f"Error analyzing matrix: {str(e)}"}


def detect_steganography_signs(image_array: np.ndarray) -> dict:
    """
    Detect possible steganography signs
    """
    try:
        # Validate input
        if image_array is None or image_array.size == 0:
            return {"error": "Invalid or empty image array"}
        
        if len(image_array.shape) != 3:
            return {"error": "Image must have 3 dimensions (height, width, channels)"}
        
        height, width, channels = image_array.shape
        total_pixels = height * width
        
        # Minimum size check
        if total_pixels < 100:
            return {"error": "Image too small for reliable analysis"}
        
        # 1. LSB (Least Significant Bit) analysis
        lsb_analysis = analyze_lsb_patterns(image_array)
        
        # 2. Entropy analysis
        entropy_analysis = calculate_entropy(image_array)
        
        # 3. Chi-square analysis for LSB
        chi_square_result = chi_square_test(image_array)
        
        # 4. Pixel variance analysis
        pixel_variance = analyze_pixel_variance(image_array)
        
        # Overall assessment
        suspicious_score = 0
        warnings = []
        
        # Check for errors in sub-analyses
        if "error" in lsb_analysis:
            warnings.append(f"LSB analysis error: {lsb_analysis['error']}")
        elif lsb_analysis.get("overall", {}).get("uniformity_ratio", 1) < 0.9:
            suspicious_score += 25
            warnings.append("LSB không đồng đều - có thể chứa dữ liệu ẩn")
        
        if "error" in entropy_analysis:
            warnings.append(f"Entropy analysis error: {entropy_analysis['error']}")
        elif entropy_analysis.get("average_entropy", 0) > 7.0:
            suspicious_score += 30
            warnings.append("Entropy cao - có thể chứa dữ liệu ẩn")
        
        if "error" in chi_square_result:
            warnings.append(f"Chi-square test error: {chi_square_result['error']}")
        elif chi_square_result.get("p_value", 1) < 0.05:
            suspicious_score += 25
            warnings.append("Kiểm tra Chi-square cho thấy LSB bất thường")
        
        if "error" in pixel_variance:
            warnings.append(f"Pixel variance error: {pixel_variance['error']}")
        elif pixel_variance.get("high_variance_ratio", 0) > 0.25:
            suspicious_score += 15
            warnings.append("Độ biến thiên pixel cao")
        
        # Additional checks for PVD-specific patterns
        pvd_patterns = detect_pvd_patterns(image_array)
        if pvd_patterns.get("suspicious_difference_patterns", False):
            suspicious_score += 20
            warnings.append("Phát hiện mẫu khác biệt pixel đặc trưng của PVD")
        
        # Risk level classification
        if suspicious_score >= 70:
            risk_level = "Rất cao"
            conclusion = "Rất có khả năng chứa dữ liệu ẩn"
        elif suspicious_score >= 50:
            risk_level = "Cao"
            conclusion = "Có khả năng cao chứa dữ liệu ẩn"
        elif suspicious_score >= 25:
            risk_level = "Trung bình"
            conclusion = "Có thể chứa dữ liệu ẩn"
        else:
            risk_level = "Thấp"
            conclusion = "Không có dấu hiệu rõ ràng của dữ liệu ẩn"
        
        return {
            "suspicious_score": suspicious_score,
            "risk_level": risk_level,
            "conclusion": conclusion,
            "warnings": warnings,
            "image_info": {
                "dimensions": f"{width}x{height}",
                "total_pixels": total_pixels,
                "channels": channels
            },
            "detailed_analysis": {
                "lsb_analysis": lsb_analysis,
                "entropy_analysis": entropy_analysis,
                "chi_square_test": chi_square_result,
                "pixel_variance": pixel_variance,
                "pvd_patterns": pvd_patterns
            }
        }
    except Exception as e:
        return {"error": f"Error detecting steganography: {str(e)}"}


def analyze_lsb_patterns(image_array: np.ndarray) -> dict:
    """
    Analyze LSB patterns
    """
    try:
        # Get LSB of all pixels across all channels
        lsb_bits = image_array & 1
        
        # Count 0s and 1s in LSB for each channel
        channel_analysis = []
        for channel in range(image_array.shape[2]):
            channel_lsb = lsb_bits[:, :, channel]
            zeros = np.sum(channel_lsb == 0)
            ones = np.sum(channel_lsb == 1)
            total = zeros + ones
            
            # Calculate uniformity ratio (close to 50-50 is normal)
            if total > 0:
                zeros_pct = zeros / total * 100
                ones_pct = ones / total * 100
                uniformity_ratio = min(zeros, ones) / max(zeros, ones) if max(zeros, ones) > 0 else 0
            else:
                zeros_pct = ones_pct = uniformity_ratio = 0
            
            channel_analysis.append({
                "zeros_count": int(zeros),
                "ones_count": int(ones),
                "total_bits": int(total),
                "zeros_percentage": float(zeros_pct),
                "ones_percentage": float(ones_pct),
                "uniformity_ratio": float(uniformity_ratio)
            })
        
        # Overall analysis
        total_zeros = sum(ch["zeros_count"] for ch in channel_analysis)
        total_ones = sum(ch["ones_count"] for ch in channel_analysis)
        total_bits = total_zeros + total_ones
        
        overall_uniformity = min(total_zeros, total_ones) / max(total_zeros, total_ones) if max(total_zeros, total_ones) > 0 else 0
        
        return {
            "overall": {
                "zeros_count": int(total_zeros),
                "ones_count": int(total_ones),
                "total_bits": int(total_bits),
                "zeros_percentage": float(total_zeros / total_bits * 100) if total_bits > 0 else 0,
                "ones_percentage": float(total_ones / total_bits * 100) if total_bits > 0 else 0,
                "uniformity_ratio": float(overall_uniformity)
            },
            "by_channel": {
                "red": channel_analysis[0] if len(channel_analysis) > 0 else {},
                "green": channel_analysis[1] if len(channel_analysis) > 1 else {},
                "blue": channel_analysis[2] if len(channel_analysis) > 2 else {}
            }
        }
    except Exception as e:
        return {"error": str(e)}


def calculate_entropy(image_array: np.ndarray) -> dict:
    """
    Calculate image entropy
    """
    try:
        entropies = []
        
        for channel in range(image_array.shape[2]):
            channel_data = image_array[:, :, channel].flatten()
            
            # Calculate entropy
            value_counts = np.bincount(channel_data, minlength=256)
            probabilities = value_counts / len(channel_data)
            probabilities = probabilities[probabilities > 0]  # Remove zero probabilities
            
            entropy = -np.sum(probabilities * np.log2(probabilities))
            entropies.append(float(entropy))
        
        return {
            "red_entropy": entropies[0],
            "green_entropy": entropies[1],
            "blue_entropy": entropies[2],
            "average_entropy": float(np.mean(entropies))
        }
    except Exception as e:
        return {"error": str(e)}


def chi_square_test(image_array: np.ndarray) -> dict:
    """
    Chi-square test for LSB
    """
    try:
        # Take red channel for testing
        red_channel = image_array[:, :, 0].flatten()
        
        # Group pixels into pairs
        pairs = red_channel.reshape(-1, 2) if len(red_channel) % 2 == 0 else red_channel[:-1].reshape(-1, 2)
        
        # Count pair types
        observed = np.zeros(4)
        for pair in pairs:
            p0, p1 = pair[0], pair[1]
            if p0 % 2 == 0 and p1 % 2 == 0:
                observed[0] += 1  # even-even
            elif p0 % 2 == 0 and p1 % 2 == 1:
                observed[1] += 1  # even-odd
            elif p0 % 2 == 1 and p1 % 2 == 0:
                observed[2] += 1  # odd-even
            else:
                observed[3] += 1  # odd-odd
        
        # Expected frequencies (25% each for random data)
        total_pairs = len(pairs)
        expected = np.full(4, total_pairs / 4)
        
        # Chi-square statistic
        chi_square = np.sum((observed - expected) ** 2 / expected)
        
        # Degrees of freedom = 3 (4 categories - 1)
        # Better p-value approximation using scipy-like calculation
        # For chi-square with 3 df, critical values: 7.815 (p=0.05), 11.345 (p=0.01)
        if chi_square < 7.815:
            p_value = 0.5  # p > 0.05
        elif chi_square < 11.345:
            p_value = 0.03  # 0.01 < p < 0.05
        else:
            p_value = 0.005  # p < 0.01
        
        return {
            "chi_square_statistic": float(chi_square),
            "p_value": float(p_value),
            "degrees_of_freedom": 3,
            "observed_frequencies": observed.tolist(),
            "expected_frequencies": expected.tolist()
        }
    except Exception as e:
        return {"error": str(e)}


def analyze_pixel_variance(image_array: np.ndarray) -> dict:
    """
    Analyze pixel variance
    """
    try:
        # Calculate variance for each channel
        variances = []
        for channel in range(image_array.shape[2]):
            variance = np.var(image_array[:, :, channel])
            variances.append(float(variance))
        
        # Analyze local variance (divide image into blocks)
        block_size = 8
        height, width = image_array.shape[:2]
        high_variance_blocks = 0
        total_blocks = 0
        
        for i in range(0, height - block_size, block_size):
            for j in range(0, width - block_size, block_size):
                block = image_array[i:i+block_size, j:j+block_size, 0]
                block_variance = np.var(block)
                
                if block_variance > 500:  # Adjusted threshold for high variance
                    high_variance_blocks += 1
                total_blocks += 1
        
        high_variance_ratio = high_variance_blocks / total_blocks if total_blocks > 0 else 0
        
        return {
            "red_variance": variances[0],
            "green_variance": variances[1],
            "blue_variance": variances[2],
            "average_variance": float(np.mean(variances)),
            "high_variance_blocks": high_variance_blocks,
            "total_blocks": total_blocks,
            "high_variance_ratio": float(high_variance_ratio)
        }
    except Exception as e:
        return {"error": str(e)}


@app.post("/analyze")
async def analyze_image(
    image: UploadFile = File(..., description="Image to analyze (PNG, JPG, JPEG, BMP)")
):
    """
    Comprehensive image analysis to check information and detect steganography
    
    - **image**: Upload image file to analyze
    
    Returns:
    - Basic image information (name, size, dimensions)
    - RGB color histogram
    - Sample pixel matrix
    - Hidden data detection analysis
    """
    # Check file type
    allowed_types = ["image/jpeg", "image/jpg", "image/png", "image/bmp"]
    if image.content_type not in allowed_types:
        raise HTTPException(
            status_code=400, 
            detail=f"File type {image.content_type} not supported. Use PNG, JPG, JPEG, or BMP"
        )
    
    try:
        # Read file information
        file_content = await image.read()
        file_size = len(file_content)
        
        # Create file hash
        file_hash = hashlib.md5(file_content).hexdigest()
        
        # Reset file pointer and load image
        await image.seek(0)
        image_array = load_image_from_upload(image)
        
        height, width, channels = image_array.shape
        
        # 1. Basic information
        basic_info = {
            "filename": image.filename or "unknown",
            "file_size": f"{file_size:,} bytes",
            "file_size_mb": round(file_size / (1024 * 1024), 2),
            "hash_md5": file_hash,
            "image_size": f"{width} x {height}",
            "channels": channels,
            "total_pixels": width * height,
            "file_type": image.content_type
        }
        
        # 2. RGB color histogram
        rgb_histogram = calculate_rgb_histogram(image_array)
        
        # 3. Pixel matrix (sample)
        pixel_matrix = analyze_pixel_matrix(image_array, sample_size=16)
        
        # 4. Steganography detection
        steganography_analysis = detect_steganography_signs(image_array)
        
        # 5. Pixel statistics
        pixel_stats = {
            "pixel_min_values": {
                "red": int(np.min(image_array[:, :, 0])),
                "green": int(np.min(image_array[:, :, 1])),
                "blue": int(np.min(image_array[:, :, 2]))
            },
            "pixel_max_values": {
                "red": int(np.max(image_array[:, :, 0])),
                "green": int(np.max(image_array[:, :, 1])),
                "blue": int(np.max(image_array[:, :, 2]))
            },
            "pixel_mean_values": {
                "red": float(np.mean(image_array[:, :, 0])),
                "green": float(np.mean(image_array[:, :, 1])),
                "blue": float(np.mean(image_array[:, :, 2]))
            }
        }
        
        response_data = {
            "success": True,
            "message": "Image analysis completed successfully",
            "basic_info": basic_info,
            "rgb_histogram": rgb_histogram,
            "pixel_matrix": pixel_matrix,
            "pixel_statistics": pixel_stats,
            "steganography_analysis": steganography_analysis
        }
        
        return ensure_json_safe(response_data)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during analysis: {str(e)}")


def detect_pvd_patterns(image_array: np.ndarray) -> dict:
    """
    Detect patterns specific to PVD steganography
    """
    try:
        height, width, channels = image_array.shape
        
        # Analyze pixel differences in adjacent pairs
        horizontal_diffs = []
        vertical_diffs = []
        
        # Calculate horizontal differences
        for i in range(height):
            for j in range(0, width - 1, 2):  # Process pairs
                pixel1 = image_array[i, j, 0]  # Red channel
                pixel2 = image_array[i, j + 1, 0]
                diff = abs(int(pixel1) - int(pixel2))
                horizontal_diffs.append(diff)
        
        # Calculate vertical differences
        for i in range(0, height - 1, 2):  # Process pairs
            for j in range(width):
                pixel1 = image_array[i, j, 0]  # Red channel
                pixel2 = image_array[i + 1, j, 0]
                diff = abs(int(pixel1) - int(pixel2))
                vertical_diffs.append(diff)
        
        # Analyze difference patterns
        if horizontal_diffs:
            h_diff_array = np.array(horizontal_diffs)
            h_mean_diff = np.mean(h_diff_array)
            h_std_diff = np.std(h_diff_array)
            
            # Count differences in PVD ranges
            pvd_ranges = [7, 15, 31, 63, 127, 255]
            h_range_counts = []
            for i in range(len(pvd_ranges)):
                if i == 0:
                    count = np.sum(h_diff_array <= pvd_ranges[i])
                else:
                    count = np.sum((h_diff_array > pvd_ranges[i-1]) & (h_diff_array <= pvd_ranges[i]))
                h_range_counts.append(count)
        else:
            h_mean_diff = h_std_diff = 0
            h_range_counts = [0] * 6
        
        if vertical_diffs:
            v_diff_array = np.array(vertical_diffs)
            v_mean_diff = np.mean(v_diff_array)
            v_std_diff = np.std(v_diff_array)
            
            # Count differences in PVD ranges
            v_range_counts = []
            for i in range(len(pvd_ranges)):
                if i == 0:
                    count = np.sum(v_diff_array <= pvd_ranges[i])
                else:
                    count = np.sum((v_diff_array > pvd_ranges[i-1]) & (v_diff_array <= pvd_ranges[i]))
                v_range_counts.append(count)
        else:
            v_mean_diff = v_std_diff = 0
            v_range_counts = [0] * 6
        
        # Check for suspicious patterns
        total_h_pairs = len(horizontal_diffs)
        total_v_pairs = len(vertical_diffs)
        
        # Look for uneven distribution in PVD ranges (suspicious)
        suspicious_patterns = False
        if total_h_pairs > 0 and total_v_pairs > 0:
            # Check if certain ranges have unusually high or low counts
            expected_ratio = 1.0 / 6  # Each range should have roughly 1/6 of pairs
            
            for count in h_range_counts + v_range_counts:
                total_pairs = total_h_pairs if count in h_range_counts else total_v_pairs
                actual_ratio = count / total_pairs if total_pairs > 0 else 0
                
                # If any range deviates significantly from expected
                if actual_ratio > expected_ratio * 2 or actual_ratio < expected_ratio * 0.5:
                    suspicious_patterns = True
                    break
        
        return {
            "horizontal_differences": {
                "mean": float(h_mean_diff),
                "std": float(h_std_diff),
                "total_pairs": total_h_pairs,
                "range_distribution": [int(x) for x in h_range_counts]
            },
            "vertical_differences": {
                "mean": float(v_mean_diff),
                "std": float(v_std_diff),
                "total_pairs": total_v_pairs,
                "range_distribution": [int(x) for x in v_range_counts]
            },
            "pvd_ranges": pvd_ranges,
            "suspicious_difference_patterns": suspicious_patterns
        }
    except Exception as e:
        return {"error": f"Error detecting PVD patterns: {str(e)}"}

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


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

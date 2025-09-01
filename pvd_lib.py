import numpy as np
import cv2
from typing import Tuple, List
import hashlib
from cryptography.fernet import Fernet
import base64


class PVDSteganography:
    """
    Pixel Value Differencing (PVD) Steganography implementation
    Hides secret messages in images by modifying pixel differences
    """
    
    def __init__(self):
        # Range table for PVD - defines how many bits can be hidden based on difference value
        self.range_table = [
            (0, 7, 3),      # Lower range: 0-7, can hide 3 bits
            (8, 15, 3),     # Range: 8-15, can hide 3 bits
            (16, 31, 4),    # Range: 16-31, can hide 4 bits
            (32, 63, 5),    # Range: 32-63, can hide 5 bits
            (64, 127, 6),   # Range: 64-127, can hide 6 bits
            (128, 255, 7),  # Higher range: 128-255, can hide 7 bits
        ]
    
    def _generate_key_from_password(self, password: str) -> bytes:
        """
        Generate a Fernet key from password using SHA256
        """
        # Use SHA256 to create a 32-byte key from password
        key = hashlib.sha256(password.encode()).digest()
        # Fernet requires base64-encoded 32-byte key
        return base64.urlsafe_b64encode(key)
    
    def _encrypt_message(self, message: str, password: str) -> str:
        """
        Encrypt message using password-derived key
        """
        if not password.strip():
            return message  # No encryption if no password
        
        key = self._generate_key_from_password(password)
        fernet = Fernet(key)
        encrypted = fernet.encrypt(message.encode())
        return base64.urlsafe_b64encode(encrypted).decode()
    
    def _decrypt_message(self, encrypted_message: str, password: str) -> str:
        """
        Decrypt message using password-derived key
        """
        if not password.strip():
            return encrypted_message  # No decryption if no password
        
        try:
            key = self._generate_key_from_password(password)
            fernet = Fernet(key)
            encrypted_bytes = base64.urlsafe_b64decode(encrypted_message.encode())
            decrypted = fernet.decrypt(encrypted_bytes)
            return decrypted.decode()
        except Exception as e:
            raise ValueError(f"Decryption failed - incorrect password or corrupted data: {str(e)}")
    
    def _get_capacity(self, diff: int) -> int:
        """
        Get the number of bits that can be hidden based on pixel difference
        
        Args:
            diff: Absolute difference between two pixels
            
        Returns:
            Number of bits that can be hidden
        """
        for lower, upper, bits in self.range_table:
            if lower <= diff <= upper:
                return bits
        return 0
    
    def _get_range_bounds(self, diff: int) -> Tuple[int, int]:
        """
        Get the range bounds for a given difference value
        
        Args:
            diff: Absolute difference between two pixels
            
        Returns:
            Tuple of (lower_bound, upper_bound) for the range
        """
        for lower, upper, _ in self.range_table:
            if lower <= diff <= upper:
                return lower, upper
        return 0, 0
    
    def _string_to_bits(self, message: str) -> str:
        """
        Convert string message to binary representation
        
        Args:
            message: Text message to convert
            
        Returns:
            Binary string representation
        """
        # Add delimiter to mark end of message
        message += '\0'
        binary = ''.join(format(ord(char), '08b') for char in message)
        return binary
    
    def _bits_to_string(self, bits: str) -> str:
        """
        Convert binary string back to text message
        
        Args:
            bits: Binary string
            
        Returns:
            Decoded text message
        """
        # Process bits in chunks of 8
        message = ""
        for i in range(0, len(bits) - 7, 8):  # Ensure we have complete bytes
            byte = bits[i:i+8]
            try:
                char_code = int(byte, 2)
                if char_code == 0:  # Null terminator
                    break
                if 32 <= char_code <= 126:  # Printable ASCII only
                    message += chr(char_code)
                else:
                    # Non-printable character, might be noise
                    break
            except (ValueError, OverflowError):
                # Invalid byte, stop processing
                break
        return message
    
    def embed_message(self, image: np.ndarray, message: str, password: str = "") -> np.ndarray:
        """
        Embed secret message into image using PVD technique with optional password encryption
        
        Args:
            image: Input RGB image as numpy array
            message: Secret message to hide
            password: Password for encryption (optional)
            
        Returns:
            Stego image with embedded message
        """
        if len(image.shape) != 3 or image.shape[2] != 3:
            raise ValueError("Image must be RGB (3 channels)")
        
        # Encrypt message if password provided
        if password.strip():
            encrypted_message = self._encrypt_message(message, password)
            print("Standard PVD: Using password encryption")
        else:
            encrypted_message = message
        
        # Convert message to binary
        binary_message = self._string_to_bits(encrypted_message)
        message_length = len(binary_message)
        
        # Create copy of image for modification
        stego_image = image.copy()
        height, width, channels = image.shape
        
        # Track bit embedding progress
        bit_index = 0
        
        print(f"Standard PVD: Embedding {message_length} bits...")
        
        # Process each color channel
        for channel in range(channels):
            if bit_index >= message_length:
                break
                
            # Process image in 2x1 blocks (pixel pairs)
            for row in range(height):
                for col in range(0, width - 1, 2):  # Step by 2 for pixel pairs
                    if bit_index >= message_length:
                        break
                    
                    # Get pixel pair
                    pixel1 = int(stego_image[row, col, channel])
                    pixel2 = int(stego_image[row, col + 1, channel])
                    
                    # Calculate original difference
                    original_diff = abs(pixel1 - pixel2)
                    
                    # Get embedding capacity for this difference
                    capacity = self._get_capacity(original_diff)
                    
                    if capacity > 0 and bit_index < message_length:
                        # Get bits to embed
                        bits_to_embed = min(capacity, message_length - bit_index)
                        secret_bits = binary_message[bit_index:bit_index + bits_to_embed]
                        
                        # Pad to full capacity with zeros for consistent extraction
                        secret_bits_padded = secret_bits.ljust(capacity, '0')
                        secret_value = int(secret_bits_padded, 2)
                        
                        # Get range bounds
                        lower_bound, upper_bound = self._get_range_bounds(original_diff)
                        
                        # Calculate new difference
                        new_diff = lower_bound + secret_value
                        
                        # Determine which pixel is larger to maintain pixel relationship
                        if pixel1 >= pixel2:
                            # pixel1 is larger, so new_pixel1 = pixel2 + new_diff
                            new_pixel1 = pixel2 + new_diff
                            new_pixel2 = pixel2
                        else:
                            # pixel2 is larger, so new_pixel2 = pixel1 + new_diff  
                            new_pixel2 = pixel1 + new_diff
                            new_pixel1 = pixel1
                        
                        # Ensure pixel values are within valid range [0, 255]
                        new_pixel1 = max(0, min(255, new_pixel1))
                        new_pixel2 = max(0, min(255, new_pixel2))
                        
                        # Update pixels in stego image
                        stego_image[row, col, channel] = new_pixel1
                        stego_image[row, col + 1, channel] = new_pixel2
                        
                        bit_index += bits_to_embed
        
        if bit_index < message_length:
            print(f"Warning: Only embedded {bit_index}/{message_length} bits")
        else:
            print(f"Successfully embedded all {message_length} bits")
        
        return stego_image
    
    def extract_message(self, image: np.ndarray, password: str = "") -> str:
        """
        Extract hidden message from stego image using PVD technique with optional password decryption
        
        Args:
            image: Stego image containing hidden message
            password: Password for decryption (optional)
            
        Returns:
            Extracted secret message
        """
        if len(image.shape) != 3 or image.shape[2] != 3:
            raise ValueError("Image must be RGB (3 channels)")
        
        height, width, channels = image.shape
        extracted_bits = ""
        
        print("Standard PVD: Extracting message...")
        if password.strip():
            print("Standard PVD: Using password decryption")
        
        # Process each color channel in same order as embedding
        for channel in range(channels):
            # Process image in 2x1 blocks (pixel pairs)
            for row in range(height):
                for col in range(0, width - 1, 2):  # Step by 2 for pixel pairs
                    # Get pixel pair
                    pixel1 = int(image[row, col, channel])
                    pixel2 = int(image[row, col + 1, channel])
                    
                    # Calculate current difference
                    current_diff = abs(pixel1 - pixel2)
                    
                    # Get embedding capacity for this difference
                    capacity = self._get_capacity(current_diff)
                    
                    if capacity > 0:
                        # Get range bounds
                        lower_bound, upper_bound = self._get_range_bounds(current_diff)
                        
                        # Extract hidden value (difference from lower bound)
                        hidden_value = current_diff - lower_bound
                        
                        # Convert to binary with exact bit width
                        hidden_bits = format(hidden_value, f'0{capacity}b')
                        extracted_bits += hidden_bits
                        
                        # Check for end delimiter every 8 bits
                        while len(extracted_bits) >= 8:
                            # Take chunks of 8 bits
                            if len(extracted_bits) % 8 == 0:
                                decoded = self._bits_to_string(extracted_bits)
                                if decoded and '\0' in decoded:
                                    encrypted_message = decoded.split('\0')[0]
                                    try:
                                        if password.strip():
                                            return self._decrypt_message(encrypted_message, password)
                                        else:
                                            return encrypted_message
                                    except ValueError as e:
                                        if password.strip():
                                            raise ValueError(f"Extraction failed: {str(e)}")
                                        else:
                                            return encrypted_message
                            break
        
        # Final attempt to decode if no null terminator found
        decoded = self._bits_to_string(extracted_bits)
        if decoded and '\0' in decoded:
            encrypted_message = decoded.split('\0')[0]
            try:
                if password.strip():
                    return self._decrypt_message(encrypted_message, password)
                else:
                    return encrypted_message
            except ValueError:
                return encrypted_message
        return self._bits_to_string(extracted_bits)


# Convenience functions for easy usage
def embed_message(image: np.ndarray, message: str, password: str = "") -> np.ndarray:
    """
    Embed message into image using PVD steganography with optional password
    
    Args:
        image: Input RGB image as numpy array
        message: Secret message to hide
        password: Password for encryption (optional)
        
    Returns:
        Stego image with embedded message
    """
    pvd = PVDSteganography()
    return pvd.embed_message(image, message, password)


def extract_message(image: np.ndarray, password: str = "") -> str:
    """
    Extract message from stego image with optional password
    
    Args:
        image: Stego image containing hidden message
        password: Password for decryption (optional)
        
    Returns:
        Extracted secret message
    """
    pvd = PVDSteganography()
    return pvd.extract_message(image, password)


if __name__ == "__main__":
    # Simple test
    print("PVD Steganography Library - Test Mode")
    
    # Create a test image
    test_image = np.random.randint(0, 256, (100, 100, 3), dtype=np.uint8)
    test_message = "Hello, this is a secret message!"
    
    print(f"Original message: {test_message}")
    
    # Embed message
    stego_image = embed_message(test_image, test_message)
    
    # Extract message
    extracted_message = extract_message(stego_image)
    
    print(f"Extracted message: {extracted_message}")
    
    # Check if extraction was successful
    if extracted_message == test_message:
        print("✅ Test passed! Message embedded and extracted successfully.")
    else:
        print("❌ Test failed! Extracted message doesn't match original.")
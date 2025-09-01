import numpy as np
import cv2
from typing import Tuple, List
import hashlib
from cryptography.fernet import Fernet
import base64


class CustomPVDSteganography:
    """
    Custom Pixel Value Differencing (PVD) Steganography implementation
    Uses a different range table and embedding strategy for comparison
    """
    
    def __init__(self):
        # Custom range table - different from standard PVD
        self.range_table = [
            (0, 3, 2),      # Very low range: 0-3, can hide 2 bits
            (4, 11, 3),     # Low range: 4-11, can hide 3 bits
            (12, 23, 4),    # Medium-low range: 12-23, can hide 4 bits
            (24, 47, 5),    # Medium range: 24-47, can hide 5 bits
            (48, 95, 6),    # Medium-high range: 48-95, can hide 6 bits
            (96, 191, 7),   # High range: 96-191, can hide 7 bits
            (192, 255, 8),  # Very high range: 192-255, can hide 8 bits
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
        """
        for lower, upper, bits in self.range_table:
            if lower <= diff <= upper:
                return bits
        return 0
    
    def _get_range_bounds(self, diff: int) -> Tuple[int, int]:
        """
        Get the range bounds for a given difference value
        """
        for lower, upper, _ in self.range_table:
            if lower <= diff <= upper:
                return lower, upper
        return 0, 0
    
    def _string_to_bits(self, message: str) -> str:
        """
        Convert string message to binary representation
        """
        # Add delimiter to mark end of message
        message += '\0'
        binary = ''.join(format(ord(char), '08b') for char in message)
        return binary
    
    def _bits_to_string(self, bits: str) -> str:
        """
        Convert binary string back to text message
        """
        message = ""
        for i in range(0, len(bits) - 7, 8):
            byte = bits[i:i+8]
            try:
                char_code = int(byte, 2)
                if char_code == 0:  # Null terminator
                    break
                if 32 <= char_code <= 126:  # Printable ASCII
                    message += chr(char_code)
                else:
                    break
            except (ValueError, OverflowError):
                break
        return message
    
    def embed_message(self, image: np.ndarray, message: str, password: str = "") -> np.ndarray:
        """
        Embed encrypted message into image using custom PVD technique
        
        Args:
            image: Input RGB image as numpy array
            message: Secret message to hide
            password: Password for encryption (optional)
            
        Returns:
            Stego image with embedded encrypted message
        """
        if len(image.shape) != 3 or image.shape[2] != 3:
            raise ValueError("Image must be RGB (3 channels)")
        
        # Encrypt message if password provided
        encrypted_message = self._encrypt_message(message, password)
        
        # Convert encrypted message to binary
        binary_message = self._string_to_bits(encrypted_message)
        message_length = len(binary_message)
        
        # Create copy of image for modification
        stego_image = image.copy()
        height, width, channels = image.shape
        
        # Track bit embedding progress
        bit_index = 0
        
        print(f"Custom PVD: Embedding {message_length} bits...")
        if password.strip():
            print("Using password encryption")
        
        # Process each color channel (different order - start from blue for variation)
        for channel in [2, 0, 1]:  # B, R, G order instead of R, G, B
            if bit_index >= message_length:
                break
                
            # Process image in 2x1 blocks (pixel pairs) with different pattern
            for row in range(0, height, 2):  # Skip every other row initially
                for col in range(0, width - 1, 2):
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
                        
                        # Convert secret bits to integer (no padding)
                        secret_value = int(secret_bits, 2) if secret_bits else 0
                        
                        # Get range bounds
                        lower_bound, upper_bound = self._get_range_bounds(original_diff)
                        
                        # Calculate new difference using custom formula
                        new_diff = lower_bound + secret_value
                        
                        # Simplified embedding strategy - consistent with extraction
                        if pixel1 >= pixel2:
                            new_pixel1 = pixel2 + new_diff
                            new_pixel2 = pixel2
                        else:
                            new_pixel2 = pixel1 + new_diff
                            new_pixel1 = pixel1
                        
                        # Ensure pixel values are within valid range [0, 255]
                        new_pixel1 = max(0, min(255, new_pixel1))
                        new_pixel2 = max(0, min(255, new_pixel2))
                        
                        # Update pixels in stego image
                        stego_image[row, col, channel] = new_pixel1
                        stego_image[row, col + 1, channel] = new_pixel2
                        
                        bit_index += bits_to_embed
            
            # Fill remaining rows if needed
            for row in range(1, height, 2):  # Process skipped rows
                for col in range(0, width - 1, 2):
                    if bit_index >= message_length:
                        break
                    
                    # Same embedding logic for remaining pixels
                    pixel1 = int(stego_image[row, col, channel])
                    pixel2 = int(stego_image[row, col + 1, channel])
                    original_diff = abs(pixel1 - pixel2)
                    capacity = self._get_capacity(original_diff)
                    
                    if capacity > 0 and bit_index < message_length:
                        bits_to_embed = min(capacity, message_length - bit_index)
                        secret_bits = binary_message[bit_index:bit_index + bits_to_embed]
                        secret_value = int(secret_bits, 2) if secret_bits else 0
                        lower_bound, upper_bound = self._get_range_bounds(original_diff)
                        new_diff = lower_bound + secret_value
                        
                        # Use same logic as even rows for consistency
                        if pixel1 >= pixel2:
                            new_pixel1 = pixel2 + new_diff
                            new_pixel2 = pixel2
                        else:
                            new_pixel2 = pixel1 + new_diff
                            new_pixel1 = pixel1
                        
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
        Extract and decrypt hidden message from stego image
        
        Args:
            image: Stego image containing hidden message
            password: Password for decryption (optional)
            
        Returns:
            Extracted and decrypted secret message
        """
        if len(image.shape) != 3 or image.shape[2] != 3:
            raise ValueError("Image must be RGB (3 channels)")
        
        height, width, channels = image.shape
        extracted_bits = ""
        
        print("Custom PVD: Extracting message...")
        if password.strip():
            print("Using password decryption")
        
        # Process channels in same order as embedding: B, R, G order
        for channel in [2, 0, 1]:
            # Process even rows first (same as embedding)
            for row in range(0, height, 2):
                for col in range(0, width - 1, 2):
                    pixel1 = int(image[row, col, channel])
                    pixel2 = int(image[row, col + 1, channel])
                    current_diff = abs(pixel1 - pixel2)
                    capacity = self._get_capacity(current_diff)
                    
                    if capacity > 0:
                        lower_bound, upper_bound = self._get_range_bounds(current_diff)
                        hidden_value = current_diff - lower_bound
                        
                        # Ensure we don't extract more than the capacity allows
                        max_value = (1 << capacity) - 1
                        hidden_value = min(hidden_value, max_value)
                        
                        hidden_bits = format(hidden_value, f'0{capacity}b')
                        extracted_bits += hidden_bits
                        
                        # Check for end delimiter
                        if len(extracted_bits) >= 8 and len(extracted_bits) % 8 == 0:
                            decoded = self._bits_to_string(extracted_bits)
                            if '\0' in decoded:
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
            
            # Process odd rows (same as embedding)
            for row in range(1, height, 2):
                for col in range(0, width - 1, 2):
                    pixel1 = int(image[row, col, channel])
                    pixel2 = int(image[row, col + 1, channel])
                    current_diff = abs(pixel1 - pixel2)
                    capacity = self._get_capacity(current_diff)
                    
                    if capacity > 0:
                        lower_bound, upper_bound = self._get_range_bounds(current_diff)
                        hidden_value = current_diff - lower_bound
                        
                        # Ensure we don't extract more than the capacity allows
                        max_value = (1 << capacity) - 1
                        hidden_value = min(hidden_value, max_value)
                        
                        hidden_bits = format(hidden_value, f'0{capacity}b')
                        extracted_bits += hidden_bits
                        
                        if len(extracted_bits) >= 8 and len(extracted_bits) % 8 == 0:
                            decoded = self._bits_to_string(extracted_bits)
                            if '\0' in decoded:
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
        
        # Final attempt
        decoded = self._bits_to_string(extracted_bits)
        if '\0' in decoded:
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
def embed_message_custom(image: np.ndarray, message: str, password: str = "") -> np.ndarray:
    """
    Embed message into image using custom PVD steganography with optional password
    """
    pvd = CustomPVDSteganography()
    return pvd.embed_message(image, message, password)


def extract_message_custom(image: np.ndarray, password: str = "") -> str:
    """
    Extract message from stego image using custom PVD with optional password
    """
    pvd = CustomPVDSteganography()
    return pvd.extract_message(image, password)


if __name__ == "__main__":
    # Test custom PVD with password
    print("Custom PVD Steganography Library - Test Mode")
    
    test_image = np.random.randint(0, 256, (100, 100, 3), dtype=np.uint8)
    test_message = "Hello, this is a secret message!"
    test_password = "mypassword123"
    
    print(f"Original message: {test_message}")
    print(f"Using password: {test_password}")
    
    # Embed message with password
    stego_image = embed_message_custom(test_image, test_message, test_password)
    
    # Extract message with correct password
    extracted_message = extract_message_custom(stego_image, test_password)
    
    print(f"Extracted message: {extracted_message}")
    
    # Test with wrong password
    try:
        wrong_extracted = extract_message_custom(stego_image, "wrongpassword")
        print(f"Wrong password result: {wrong_extracted}")
    except ValueError as e:
        print(f"Wrong password error: {e}")
    
    # Check if extraction was successful
    if extracted_message == test_message:
        print("✅ Custom PVD test passed!")
    else:
        print("❌ Custom PVD test failed!")
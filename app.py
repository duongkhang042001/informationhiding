import streamlit as st
import numpy as np
import cv2
from PIL import Image
import matplotlib.pyplot as plt
import io
import base64
from pvd_lib import embed_message, extract_message
from pvd_lib_custom import embed_message_custom, extract_message_custom


def load_image(uploaded_file):
    """Load and convert uploaded file to RGB numpy array"""
    if uploaded_file is not None:
        # Open image using PIL
        image = Image.open(uploaded_file)
        
        # Convert to RGB if not already
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Convert to numpy array
        image_array = np.array(image)
        return image_array
    return None


def create_heatmap(original_image, stego_image):
    """Create heatmap showing differences between original and stego images"""
    # Calculate absolute difference
    diff = np.sum(np.abs(stego_image.astype(int) - original_image.astype(int)), axis=2)
    
    # Normalize to [0, 255] for better visualization
    if diff.max() > 0:
        diff_normalized = (diff / diff.max() * 255).astype(np.uint8)
    else:
        diff_normalized = diff.astype(np.uint8)
    
    # Create matplotlib figure
    fig, ax = plt.subplots(figsize=(10, 8))
    im = ax.imshow(diff_normalized, cmap='hot', interpolation='nearest')
    ax.set_title('Heatmap of Pixel Differences\n(Red = High Difference, Dark = Low Difference)', 
                fontsize=12, pad=20)
    ax.axis('off')
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax, shrink=0.8)
    cbar.set_label('Difference Intensity', rotation=270, labelpad=20)
    
    plt.tight_layout()
    return fig


def image_to_bytes(image_array):
    """Convert numpy image array to bytes for download"""
    # Convert to PIL Image
    pil_image = Image.fromarray(image_array.astype(np.uint8))
    
    # Save to bytes buffer
    img_buffer = io.BytesIO()
    pil_image.save(img_buffer, format='PNG')
    img_buffer.seek(0)
    
    return img_buffer.getvalue()


def calculate_image_stats(original, stego):
    """Calculate and display image statistics"""
    # Calculate MSE (Mean Square Error)
    mse = np.mean((original.astype(float) - stego.astype(float)) ** 2)
    
    # Calculate PSNR (Peak Signal-to-Noise Ratio)
    if mse == 0:
        psnr = float('inf')
    else:
        psnr = 20 * np.log10(255.0 / np.sqrt(mse))
    
    # Calculate percentage of pixels changed
    diff_mask = np.any(original != stego, axis=2)
    pixels_changed = np.sum(diff_mask)
    total_pixels = original.shape[0] * original.shape[1]
    change_percentage = (pixels_changed / total_pixels) * 100
    
    return mse, psnr, change_percentage


def main():
    st.set_page_config(
        page_title="PVD Steganography Tool",
        page_icon="🔐",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Custom CSS for better styling
    st.markdown("""
    <style>
    .main-header {
        text-align: center;
        color: #2E86C1;
        font-size: 2.5rem;
        font-weight: bold;
        margin-bottom: 2rem;
    }
    .section-header {
        color: #1B4F72;
        font-size: 1.5rem;
        font-weight: bold;
        margin-top: 2rem;
        margin-bottom: 1rem;
    }
    .info-box {
        background-color: #EBF5FB;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 5px solid #3498DB;
        margin: 1rem 0;
    }
    .success-box {
        background-color: #E8F8F5;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 5px solid #27AE60;
        margin: 1rem 0;
    }
    .warning-box {
        background-color: #FEF9E7;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 5px solid #F39C12;
        margin: 1rem 0;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown('<div class="main-header">🔐 PVD Steganography Tool</div>', unsafe_allow_html=True)
    
    # Sidebar with information
    with st.sidebar:
        st.markdown("### 📋 About PVD Steganography")
        st.markdown("""
        **Pixel Value Differencing (PVD)** is a steganographic technique that:
        
        - Hides secret messages in images
        - Uses pixel pair differences to determine embedding capacity
        - Maintains good visual quality
        - Provides variable embedding capacity based on image content
        
        **How it works:**
        1. Divides image into pixel pairs
        2. Calculates difference between pixels
        3. Determines embedding capacity based on difference range
        4. Modifies pixel values to embed secret bits
        
        **Available Algorithms:**
        
        **Standard PVD:**
        - Range: 0-7 (3 bits), 8-15 (3 bits), 16-31 (4 bits), etc.
        - Processes R, G, B channels in order
        - Password encryption with Fernet
        
        **Custom PVD:**
        - Range: 0-3 (2 bits), 4-11 (3 bits), 12-23 (4 bits), etc.
        - Processes B, R, G channels in order
        - Different embedding pattern for comparison
        """)
        
        st.markdown("### 🔧 Supported Formats")
        st.markdown("- **Input:** PNG, JPG, JPEG, BMP")
        st.markdown("- **Output:** PNG (recommended for lossless quality)")
    
    # Main content tabs
    tab1, tab2 = st.tabs(["🔒 Embed Message", "🔓 Extract Message"])
    
    with tab1:
        st.markdown('<div class="section-header">Embed Secret Message</div>', unsafe_allow_html=True)
        
        # File uploader for original image
        uploaded_file = st.file_uploader(
            "Choose an image file to hide your message in:",
            type=['png', 'jpg', 'jpeg', 'bmp'],
            key="embed_uploader"
        )
        
        if uploaded_file is not None:
            # Load and display original image
            original_image = load_image(uploaded_file)
            
            if original_image is not None:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("**📸 Original Image**")
                    st.image(original_image, caption=f"Size: {original_image.shape[1]}×{original_image.shape[0]} pixels")
                
                # Algorithm selection for embedding
                st.markdown("### ⚙️ Algorithm Selection")
                col1, col2 = st.columns(2)
                with col1:
                    embed_algorithm = st.selectbox(
                        "Choose PVD Algorithm:",
                        ["Standard PVD", "Custom PVD"],
                        help="Select which PVD implementation to use for embedding",
                        key="embed_algorithm_select"
                    )
                with col2:
                    if embed_algorithm == "Standard PVD":
                        st.info("📊 **Standard PVD**\n\n- Range: 0-7 (3 bits), 8-15 (3 bits), etc.\n- RGB channel order\n- Traditional implementation")
                    else:
                        st.info("🔧 **Custom PVD**\n\n- Range: 0-3 (2 bits), 4-11 (3 bits), etc.\n- BGR channel order\n- Alternative algorithm")
                
                # Message input
                st.markdown("### 💬 Secret Message")
                secret_message = st.text_area(
                    "Enter your secret message:",
                    placeholder="Type your secret message here...",
                    help="Enter the text message you want to hide in the image.",
                    height=100
                )
                
                # Password input
                st.markdown("### 🔒 Password Protection (Optional)")
                password = st.text_input(
                    "Enter password for encryption:",
                    type="password",
                    placeholder="Leave empty for no encryption",
                    help="Password will be used to encrypt your message before embedding."
                )
                
                # Embed button
                if st.button("🔒 Embed Message", type="primary", use_container_width=True):
                    if secret_message.strip():
                        with st.spinner(f"Embedding message using {embed_algorithm}... This may take a moment."):
                            try:
                                # Choose algorithm and embed the message
                                if embed_algorithm == "Standard PVD":
                                    stego_image = embed_message(original_image, secret_message, password)
                                else:  # Custom PVD
                                    stego_image = embed_message_custom(original_image, secret_message, password)
                                
                                # Store in session state
                                st.session_state['original_image'] = original_image
                                st.session_state['stego_image'] = stego_image
                                st.session_state['embedded_message'] = secret_message
                                st.session_state['algorithm_used'] = embed_algorithm
                                st.session_state['password_used'] = bool(password.strip())
                                
                                success_msg = f"✅ Message embedded successfully using {embed_algorithm}!"
                                if password.strip():
                                    success_msg += " 🔒 (Password protected)"
                                st.success(success_msg)
                                
                            except Exception as e:
                                st.error(f"❌ Error during embedding: {str(e)}")
                    else:
                        st.warning("⚠️ Please enter a message to embed.")
                
                # Display results if embedding was successful
                if 'stego_image' in st.session_state and 'original_image' in st.session_state:
                    st.markdown("---")
                    
                    # Show algorithm and protection info
                    col_info1, col_info2, col_info3 = st.columns(3)
                    with col_info1:
                        st.metric("Algorithm Used", st.session_state.get('algorithm_used', 'Unknown'))
                    with col_info2:
                        protection_status = "Protected" if st.session_state.get('password_used', False) else "Not Protected"
                        st.metric("Password Protection", protection_status)
                    with col_info3:
                        message_len = len(st.session_state.get('embedded_message', ''))
                        st.metric("Message Length", f"{message_len} chars")
                    
                    st.markdown('<div class="section-header">📊 Results</div>', unsafe_allow_html=True)
                    
                    # Side by side comparison
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("**📸 Original Image**")
                        st.image(st.session_state['original_image'], caption="Original")
                    
                    with col2:
                        st.markdown("**🔐 Stego Image (with hidden message)**")
                        st.image(st.session_state['stego_image'], caption="After embedding")
                    
                    # Calculate and display statistics
                    mse, psnr, change_percentage = calculate_image_stats(
                        st.session_state['original_image'], 
                        st.session_state['stego_image']
                    )
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("MSE", f"{mse:.2f}")
                    with col2:
                        st.metric("PSNR (dB)", f"{psnr:.2f}")
                    with col3:
                        st.metric("Pixels Changed", f"{change_percentage:.2f}%")
                    
                    # Heatmap visualization
                    st.markdown("### 🔥 Difference Heatmap")
                    st.markdown("This heatmap shows where changes were made to hide the message:")
                    
                    try:
                        heatmap_fig = create_heatmap(
                            st.session_state['original_image'], 
                            st.session_state['stego_image']
                        )
                        st.pyplot(heatmap_fig)
                        plt.close(heatmap_fig)  # Clean up to prevent memory issues
                    except Exception as e:
                        st.error(f"Error creating heatmap: {str(e)}")
                    
                    # Download button
                    st.markdown("### 💾 Download Stego Image")
                    
                    try:
                        img_bytes = image_to_bytes(st.session_state['stego_image'])
                        
                        st.download_button(
                            label="📥 Download Stego Image",
                            data=img_bytes,
                            file_name="stego_image.png",
                            mime="image/png",
                            use_container_width=True
                        )
                        
                        st.markdown(
                            '<div class="info-box">💡 <strong>Tip:</strong> Save this image to extract the hidden message later!</div>', 
                            unsafe_allow_html=True
                        )
                    except Exception as e:
                        st.error(f"Error preparing download: {str(e)}")
    
    with tab2:
        st.markdown('<div class="section-header">🔓 Extract Hidden Message</div>', unsafe_allow_html=True)
        
        # Algorithm selection and password for extraction
        st.markdown("### ⚙️ Extraction Settings")
        col1, col2 = st.columns(2)
        with col1:
            extract_algorithm = st.selectbox(
                "Choose extraction algorithm:",
                ["Standard PVD", "Custom PVD"],
                help="Must match the algorithm used for embedding",
                key="extract_algorithm"
            )
        with col2:
            # Password input for extraction
            extract_password = st.text_input(
                "Enter password for decryption:",
                type="password",
                placeholder="Leave empty if no password was used",
                help="Password must match the one used during embedding",
                key="extract_password"
            )
        
        # Information about selected algorithm
        if extract_algorithm == "Standard PVD":
            st.info("📊 **Standard PVD Extraction**: RGB channel order, traditional range table")
        else:
            st.info("🔧 **Custom PVD Extraction**: BGR channel order, alternative range table")
        
        # File uploader for stego image
        stego_uploaded_file = st.file_uploader(
            "Choose a stego image file to extract the hidden message:",
            type=['png', 'jpg', 'jpeg', 'bmp'],
            key="extract_uploader"
        )
        
        if stego_uploaded_file is not None:
            # Load stego image
            stego_image_extract = load_image(stego_uploaded_file)
            
            if stego_image_extract is not None:
                st.markdown("**🔐 Stego Image**")
                st.image(stego_image_extract, caption=f"Size: {stego_image_extract.shape[1]}×{stego_image_extract.shape[0]} pixels")
                
                # Extract button
                if st.button("🔓 Extract Message", type="primary", use_container_width=True):
                    with st.spinner(f"Extracting hidden message using {extract_algorithm}..."):
                        try:
                            # Choose algorithm and extract the message
                            if extract_algorithm == "Standard PVD":
                                extracted_message = extract_message(stego_image_extract, extract_password)
                            else:  # Custom PVD
                                extracted_message = extract_message_custom(stego_image_extract, extract_password)
                            
                            if extracted_message:
                                st.markdown("### 📜 Extracted Message")
                                
                                # Show extraction info
                                col_info1, col_info2 = st.columns(2)
                                with col_info1:
                                    st.metric("Algorithm Used", extract_algorithm)
                                with col_info2:
                                    protection_status = "Protected" if extract_password.strip() else "Not Protected"
                                    st.metric("Password Protection", protection_status)
                                
                                st.markdown(
                                    f'<div class="success-box"><strong>Hidden message found:</strong><br><br>"{extracted_message}"</div>', 
                                    unsafe_allow_html=True
                                )
                                
                                # Display message statistics
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.metric("Message Length", f"{len(extracted_message)} characters")
                                with col2:
                                    st.metric("Word Count", f"{len(extracted_message.split())} words")
                                
                            else:
                                st.markdown(
                                    '<div class="warning-box">⚠️ <strong>No hidden message found</strong><br>This image may not contain a hidden message, or the wrong algorithm/password was used.</div>', 
                                    unsafe_allow_html=True
                                )
                                
                        except Exception as e:
                            error_msg = str(e)
                            if "password" in error_msg.lower() or "decryption" in error_msg.lower():
                                st.error(f"🔒 Password Error: {error_msg}")
                                st.info("💡 **Tip:** Make sure you're using the correct password that was used during embedding.")
                            else:
                                st.error(f"❌ Error during extraction: {error_msg}")
    
    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: #7F8C8D; font-size: 0.9rem;'>
            🔐 PVD Steganography Tool | Built with Streamlit & OpenCV | 
            <a href='https://github.com' target='_blank'>Source Code</a>
        </div>
        """, 
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
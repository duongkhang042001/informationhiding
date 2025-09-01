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
    """Tải và chuyển đổi file đã upload thành mảng numpy RGB"""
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
    """Tạo bản đồ nhiệt hiển thị sự khác biệt giữa ảnh gốc và ảnh stego"""
    # Calculate absolute difference
    diff = np.sum(np.abs(stego_image.astype(int) - original_image.astype(int)), axis=2)
    
    # Normalize to [0, 255] for better visualization
    if diff.max() > 0:
        diff_normalized = (diff / diff.max() * 255).astype(np.uint8)
    else:
        diff_normalized = diff.astype(np.uint8)
    
    # Create matplotlib figure
    fig, ax = plt.subplots(figsize=(12, 8))
    im = ax.imshow(diff_normalized, cmap='hot', interpolation='nearest')
    ax.set_title('Bản đồ Nhiệt về Sự khác biệt Pixel\n(Đỏ = Khác biệt Cao, Tối = Khác biệt Thấp)', 
                fontsize=14, pad=20, fontweight='bold')
    ax.axis('off')
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax, shrink=0.8)
    cbar.set_label('Cường độ Khác biệt', rotation=270, labelpad=20, fontsize=12)
    
    plt.tight_layout()
    return fig


def image_to_bytes(image_array):
    """Chuyển đổi mảng ảnh numpy thành bytes để tải xuống"""
    # Convert to PIL Image
    pil_image = Image.fromarray(image_array.astype(np.uint8))
    
    # Save to bytes buffer
    img_buffer = io.BytesIO()
    pil_image.save(img_buffer, format='PNG')
    img_buffer.seek(0)
    
    return img_buffer.getvalue()


def calculate_image_stats(original, stego):
    """Tính toán và hiển thị thống kê ảnh"""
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
        page_title="Công cụ Ẩn thông tin PVD",
        page_icon="🔐",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Custom CSS for better styling
    st.markdown("""
    <style>
    .main-header {
        text-align: center;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-size: 3rem;
        font-weight: bold;
        margin-bottom: 2rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
    }
    .section-header {
        color: #1B4F72;
        font-size: 1.8rem;
        font-weight: bold;
        margin-top: 2rem;
        margin-bottom: 1rem;
        border-bottom: 3px solid #3498DB;
        padding-bottom: 10px;
    }
    .info-box {
        color: blue;
        background: linear-gradient(135deg, #EBF5FB 0%, #D6EAF8 100%);
        padding: 1.5rem;
        border-radius: 15px;
        border-left: 5px solid #3498DB;
        margin: 1rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .success-box {
        color: blue;
        background: linear-gradient(135deg, #E8F8F5 0%, #D1F2EB 100%);
        padding: 1.5rem;
        border-radius: 15px;
        border-left: 5px solid #27AE60;
        margin: 1rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .warning-box {
        background: linear-gradient(135deg, #FEF9E7 0%, #FCF3CF 100%);
        padding: 1.5rem;
        border-radius: 15px;
        border-left: 5px solid #F39C12;
        margin: 1rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .metric-container {
        background: white;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        text-align: center;
    }
    .stButton > button {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        border: none;
        border-radius: 10px;
        color: white;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
    }
    .sidebar .markdown-text-container {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 1rem;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown('<div class="main-header">🔐 Công cụ Ẩn thông tin PVD</div>', unsafe_allow_html=True)
    
    # Welcome message
    st.markdown(
        """
        <div style='text-align: center; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                    color: white; padding: 20px; border-radius: 15px; margin-bottom: 30px;'>
            <h3 style='margin: 0; color: white;'>🎉 Chào mừng đến với Công cụ Ẩn thông tin PVD!</h3>
            <p style='margin: 10px 0 0 0; font-size: 1.1rem;'>
                Ẩn tin nhắn bí mật trong ảnh một cách an toàn và chuyên nghiệp
            </p>
        </div>
        """, 
        unsafe_allow_html=True
    )
    
    # Quick guide
    with st.expander("📚 Hướng dẫn Nhanh", expanded=False):
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            **🔒 Để ẩn tin nhắn:**
            1. 📂 Upload ảnh của bạn
            2. ⚙️ Chọn thuật toán PVD
            3. 💬 Nhập tin nhắn bí mật
            4. 🔐 Đặt mật khẩu (tùy chọn)
            5. 🚀 Nhấn "Ẩn Tin nhắn"
            6. 💾 Tải xuống ảnh stego
            """)
        
        with col2:
            st.markdown("""
            **🔓 Để trích xuất tin nhắn:**
            1. 📂 Upload ảnh stego
            2. ⚙️ Chọn đúng thuật toán đã dùng
            3. 🔑 Nhập mật khẩu (nếu có)
            4. 🚀 Nhấn "Trích xuất Tin nhắn"
            5. 📜 Xem tin nhắn bí mật
            """)
    
    # Sidebar with information
    # with st.sidebar:
        st.markdown("### 📋 Giới thiệu về PVD Steganography")
        st.markdown("""
        **Pixel Value Differencing (PVD)** là kỹ thuật steganography cho phép:
        
        - 🔒 Ẩn tin nhắn bí mật trong ảnh
        - 📊 Sử dụng độ chênh lệch pixel để xác định dung lượng ẩn
        - 🎨 Duy trì chất lượng hình ảnh tốt
        - ⚡ Cung cấp dung lượng ẩn linh hoạt dựa trên nội dung ảnh
        
        **🔧 Cách thức hoạt động:**
        1. Chia ảnh thành các cặp pixel
        2. Tính toán độ chênh lệch giữa các pixel
        3. Xác định dung lượng ẩn dựa trên phạm vi chênh lệch
        4. Điều chỉnh giá trị pixel để ẩn bit bí mật
        
        **🚀 Thuật toán có sẵn:**
        
        **🔹 PVD Chuẩn:**
        - Phạm vi: 0-7 (3 bits), 8-15 (3 bits), 16-31 (4 bits), v.v.
        - Xử lý kênh R, G, B theo thứ tự
        - Mã hóa mật khẩu với Fernet
        
        **🔸 PVD Tùy chỉnh:**
        - Phạm vi: 0-3 (2 bits), 4-11 (3 bits), 12-23 (4 bits), v.v.
        - Xử lý kênh B, R, G theo thứ tự  
        - Thuật toán khác để so sánh
        """)
        
        st.markdown("### 🎯 Định dạng hỗ trợ")
        st.markdown("- **📥 Đầu vào:** PNG, JPG, JPEG, BMP")
        st.markdown("- **📤 Đầu ra:** PNG (khuyến nghị cho chất lượng không mất dữ liệu)")
    
    # Main content tabs
    tab1, tab2 = st.tabs(["🔒 Ẩn Tin nhắn", "🔓 Trích xuất Tin nhắn"])
    
    with tab1:
        st.markdown('<div class="section-header">🔒 Ẩn Tin nhắn Bí mật</div>', unsafe_allow_html=True)
        
        # File uploader for original image
        uploaded_file = st.file_uploader(
            "📂 Chọn một file ảnh để ẩn tin nhắn của bạn:",
            type=['png', 'jpg', 'jpeg', 'bmp'],
            key="embed_uploader",
            help="Hỗ trợ các định dạng: PNG, JPG, JPEG, BMP"
        )
        
        if uploaded_file is not None:
            # Load and display original image
            original_image = load_image(uploaded_file)
            
            if original_image is not None:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("**📸 Ảnh Gốc**")
                    st.image(original_image, caption=f"Kích thước: {original_image.shape[1]}×{original_image.shape[0]} pixels")
                
                # Algorithm selection for embedding
                st.markdown("### ⚙️ Lựa chọn Thuật toán")
                col1, col2 = st.columns(2)
                with col1:
                    embed_algorithm = st.selectbox(
                        "Chọn Thuật toán PVD:",
                        ["PVD Chuẩn", "PVD Tùy chỉnh"],
                        help="Chọn thuật toán PVD để sử dụng cho việc ẩn tin",
                        key="embed_algorithm_select"
                    )
                with col2:
                    if embed_algorithm == "PVD Chuẩn":
                        st.info("📊 **PVD Chuẩn**\n\n- Phạm vi: 0-7 (3 bits), 8-15 (3 bits), v.v.\n- Thứ tự kênh RGB\n- Thuật toán truyền thống")
                    else:
                        st.info("🔧 **PVD Tùy chỉnh**\n\n- Phạm vi: 0-3 (2 bits), 4-11 (3 bits), v.v.\n- Thứ tự kênh BGR\n- Thuật toán thay thế")
                
                # Message input
                st.markdown("### 💬 Tin nhắn Bí mật")
                secret_message = st.text_area(
                    "Nhập tin nhắn bí mật của bạn:",
                    placeholder="Gõ tin nhắn bí mật tại đây...",
                    help="Nhập tin nhắn văn bản mà bạn muốn ẩn trong ảnh.",
                    height=100
                )
                
                # Password input
                st.markdown("### 🔒 Bảo vệ Mật khẩu (Tùy chọn)")
                password = st.text_input(
                    "Nhập mật khẩu để mã hóa:",
                    type="password",
                    placeholder="Để trống nếu không muốn mã hóa",
                    help="Mật khẩu sẽ được sử dụng để mã hóa tin nhắn trước khi ẩn."
                )
                
                # Embed button
                if st.button("🔒 Ẩn Tin nhắn", type="primary", use_container_width=True):
                    if secret_message.strip():
                        with st.spinner(f"🔄 Đang ẩn tin nhắn sử dụng {embed_algorithm}... Vui lòng chờ..."):
                            try:
                                # Choose algorithm and embed the message
                                if embed_algorithm == "PVD Chuẩn":
                                    stego_image = embed_message(original_image, secret_message, password)
                                else:  # PVD Tùy chỉnh
                                    stego_image = embed_message_custom(original_image, secret_message, password)
                                
                                # Store in session state
                                st.session_state['original_image'] = original_image
                                st.session_state['stego_image'] = stego_image
                                st.session_state['embedded_message'] = secret_message
                                st.session_state['algorithm_used'] = embed_algorithm
                                st.session_state['password_used'] = bool(password.strip())
                                
                                success_msg = f"✅ Tin nhắn đã được ẩn thành công sử dụng {embed_algorithm}!"
                                if password.strip():
                                    success_msg += " 🔒 (Được bảo vệ bằng mật khẩu)"
                                st.success(success_msg)
                                
                            except Exception as e:
                                st.error(f"❌ Lỗi trong quá trình ẩn tin: {str(e)}")
                    else:
                        st.warning("⚠️ Vui lòng nhập tin nhắn để ẩn.")
                
                # Add progress info before embedding
                if secret_message.strip() and st.session_state.get('show_embed_info', False):
                    st.info(f"📊 Sẵn sàng ẩn tin nhắn {len(secret_message)} ký tự vào ảnh {original_image.shape[1]}×{original_image.shape[0]} pixels")
                
                # Display results if embedding was successful
                if 'stego_image' in st.session_state and 'original_image' in st.session_state:
                    st.markdown("---")
                    
                    # Show algorithm and protection info
                    col_info1, col_info2, col_info3 = st.columns(3)
                    with col_info1:
                        st.metric("Thuật toán Sử dụng", st.session_state.get('algorithm_used', 'Không rõ'))
                    with col_info2:
                        protection_status = "Có bảo vệ" if st.session_state.get('password_used', False) else "Không bảo vệ"
                        st.metric("Bảo vệ Mật khẩu", protection_status)
                    with col_info3:
                        message_len = len(st.session_state.get('embedded_message', ''))
                        st.metric("Độ dài Tin nhắn", f"{message_len} ký tự")
                    
                    st.markdown('<div class="section-header">📊 Kết quả</div>', unsafe_allow_html=True)
                    
                    # Side by side comparison
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("**📸 Ảnh Gốc**")
                        st.image(st.session_state['original_image'], caption="Ảnh gốc")
                    
                    with col2:
                        st.markdown("**🔐 Ảnh Stego (có tin nhắn ẩn)**")
                        st.image(st.session_state['stego_image'], caption="Sau khi ẩn tin")
                    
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
                    st.markdown("### 🔥 Bản đồ Nhiệt Độ chênh lệch")
                    st.markdown("Bản đồ nhiệt này hiển thị nơi các thay đổi được thực hiện để ẩn tin nhắn:")
                    
                    try:
                        heatmap_fig = create_heatmap(
                            st.session_state['original_image'], 
                            st.session_state['stego_image']
                        )
                        st.pyplot(heatmap_fig)
                        plt.close(heatmap_fig)  # Clean up to prevent memory issues
                    except Exception as e:
                        st.error(f"Lỗi tạo bản đồ nhiệt: {str(e)}")
                    
                    # Download button
                    st.markdown("### 💾 Tải xuống Ảnh Stego")
                    
                    try:
                        img_bytes = image_to_bytes(st.session_state['stego_image'])
                        
                        st.download_button(
                            label="📥 Tải xuống Ảnh Stego",
                            data=img_bytes,
                            file_name="stego_image.png",
                            mime="image/png",
                            use_container_width=True
                        )
                        
                        st.markdown(
                            '<div class="info-box">💡 <strong>Mẹo:</strong> Lưu ảnh này để trích xuất tin nhắn ẩn sau này!</div>', 
                            unsafe_allow_html=True
                        )
                    except Exception as e:
                        st.error(f"Lỗi chuẩn bị tải xuống: {str(e)}")
    
    with tab2:
        st.markdown('<div class="section-header">🔓 Trích xuất Tin nhắn Ẩn</div>', unsafe_allow_html=True)
        
        # Algorithm selection and password for extraction
        st.markdown("### ⚙️ Cài đặt Trích xuất")
        col1, col2 = st.columns(2)
        with col1:
            extract_algorithm = st.selectbox(
                "Chọn thuật toán trích xuất:",
                ["PVD Chuẩn", "PVD Tùy chỉnh"],
                help="Phải khớp với thuật toán được sử dụng để ẩn tin",
                key="extract_algorithm"
            )
        with col2:
            # Password input for extraction
            extract_password = st.text_input(
                "Nhập mật khẩu để giải mã:",
                type="password",
                placeholder="Để trống nếu không sử dụng mật khẩu",
                help="Mật khẩu phải khớp với mật khẩu đã sử dụng khi ẩn tin",
                key="extract_password"
            )
        
        # Information about selected algorithm
        if extract_algorithm == "PVD Chuẩn":
            st.info("📊 **Trích xuất PVD Chuẩn**: Thứ tự kênh RGB, bảng phạm vi truyền thống")
        else:
            st.info("🔧 **Trích xuất PVD Tùy chỉnh**: Thứ tự kênh BGR, bảng phạm vi thay thế")
        
        # File uploader for stego image
        stego_uploaded_file = st.file_uploader(
            "📂 Chọn file ảnh stego để trích xuất tin nhắn ẩn:",
            type=['png', 'jpg', 'jpeg', 'bmp'],
            key="extract_uploader",
            help="Chọn ảnh có chứa tin nhắn ẩn"
        )
        
        if stego_uploaded_file is not None:
            # Load stego image
            stego_image_extract = load_image(stego_uploaded_file)
            
            if stego_image_extract is not None:
                st.markdown("**🔐 Ảnh Stego**")
                st.image(stego_image_extract, caption=f"Kích thước: {stego_image_extract.shape[1]}×{stego_image_extract.shape[0]} pixels")
                
                # Extract button
                if st.button("🔓 Trích xuất Tin nhắn", type="primary", use_container_width=True):
                    with st.spinner(f"🔄 Đang trích xuất tin nhắn ẩn sử dụng {extract_algorithm}..."):
                        try:
                            # Choose algorithm and extract the message
                            if extract_algorithm == "PVD Chuẩn":
                                extracted_message = extract_message(stego_image_extract, extract_password)
                            else:  # PVD Tùy chỉnh
                                extracted_message = extract_message_custom(stego_image_extract, extract_password)
                            
                            if extracted_message:
                                st.markdown("### 📜 Tin nhắn Đã trích xuất")
                                
                                # Show extraction info
                                col_info1, col_info2 = st.columns(2)
                                with col_info1:
                                    st.metric("Thuật toán Sử dụng", extract_algorithm)
                                with col_info2:
                                    protection_status = "Có bảo vệ" if extract_password.strip() else "Không bảo vệ"
                                    st.metric("Bảo vệ Mật khẩu", protection_status)
                                
                                st.markdown(
                                    f'<div class="success-box"><strong>Tìm thấy tin nhắn ẩn:</strong><br><br>"{extracted_message}"</div>', 
                                    unsafe_allow_html=True
                                )
                                
                                # Display message statistics
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.metric("Độ dài Tin nhắn", f"{len(extracted_message)} ký tự")
                                with col2:
                                    st.metric("Số từ", f"{len(extracted_message.split())} từ")
                                
                            else:
                                st.markdown(
                                    '<div class="warning-box">⚠️ <strong>Không tìm thấy tin nhắn ẩn</strong><br>Ảnh này có thể không chứa tin nhắn ẩn, hoặc thuật toán/mật khẩu sai đã được sử dụng.</div>', 
                                    unsafe_allow_html=True
                                )
                                
                        except Exception as e:
                            error_msg = str(e)
                            if "password" in error_msg.lower() or "decryption" in error_msg.lower():
                                st.error(f"🔒 Lỗi Mật khẩu: {error_msg}")
                                st.info("💡 **Mẹo:** Hãy chắc chắn bạn đang sử dụng đúng mật khẩu đã dùng khi ẩn tin.")
                            else:
                                st.error(f"❌ Lỗi trong quá trình trích xuất: {error_msg}")
    
    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: #7F8C8D; font-size: 0.9rem; padding: 20px;'>
            🔐 Công cụ Ẩn thông tin PVD | Được xây dựng với Streamlit & OpenCV | 
            <a href='https://github.com' target='_blank' style='color: #3498DB; text-decoration: none;'>Mã nguồn</a>
            <br><br>
            <span style='font-size: 0.8rem; color: #95A5A6;'>
                💡 Mẹo: Sử dụng định dạng PNG để đảm bảo chất lượng không mất dữ liệu khi lưu ảnh stego
            </span>
        </div>
        """, 
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
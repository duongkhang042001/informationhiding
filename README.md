# 🔐 PVD Steganography Tool

A complete implementation of Pixel Value Differencing (PVD) steganography with a user-friendly Streamlit interface and Docker containerization.

## 🌟 Features

- **Dual PVD Implementations**: 
  - **Standard PVD**: Traditional range-based algorithm (0-7: 3 bits, 8-15: 3 bits, etc.)
  - **Custom PVD**: Alternative implementation with different ranges and processing order
- **Password Protection**: AES encryption for messages using Fernet cryptography
- **Algorithm Comparison**: Switch between implementations to compare quality and performance
- **Interactive Web UI**: Beautiful Streamlit interface for easy use
- **Image Comparison**: Side-by-side view of original and stego images
- **Difference Heatmap**: Visual representation of pixel modifications
- **Quality Metrics**: MSE, PSNR, and change percentage calculations
- **Docker Support**: Ready-to-deploy containerized application
- **Multiple Formats**: Supports PNG, JPG, JPEG, and BMP images

## 🏗️ Project Structure

```
informationhiding/
├── pvd_lib.py          # Standard PVD steganography library
├── pvd_lib_custom.py   # Custom PVD implementation with different algorithm
├── app.py              # Streamlit web application
├── requirements.txt    # Python dependencies
├── Dockerfile          # Docker container configuration
├── pyproject.toml     # Python project configuration
└── README.md          # This file
```

## ⚡ Quick Commands

### For Docker Users
```bash
# Complete setup and run
docker build -t pvd-app . && docker run -d --name pvd-steganography -p 8501:8501 pvd-app

# Check if running
docker ps

# View application logs
docker logs pvd-steganography

# Stop and remove
docker stop pvd-steganography && docker rm pvd-steganography
```

### For Local Development
```bash
# Quick setup
git clone https://gitlab.com/uit-2025/informationhiding.git
cd informationhiding
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

### Testing
```bash
# Test PVD libraries
python pvd_lib.py
python pvd_lib_custom.py

# Run with specific port
streamlit run app.py --server.port 8502
```

## 🔥 Common Issues and Solutions

| Problem | Solution |
|---------|----------|
| Port 8501 already in use | Use `--server.port 8502` or stop other Streamlit apps |
| Docker build fails | Check Docker is running and you have internet connection |
| OpenCV import error | Install with `pip install opencv-python-headless` |
| Permission denied | Use `sudo` on Linux or run as administrator on Windows |
| Module not found | Activate virtual environment and reinstall requirements |
| Application won't start | Check Python version is 3.10+ with `python --version` |

## 🚀 Quick Start with Docker (Recommended)

### Prerequisites
- Docker installed on your system
- Port 8501 available on your machine

### Steps

1. **Build the Docker image:**
   ```bash
   docker build -t pvd-app .
   ```

2. **Run the container:**
   ```bash
   docker run -p 8501:8501 pvd-app
   ```
   
   **Alternative with custom name:**
   ```bash
   docker run -d --name pvd-steganography -p 8501:8501 pvd-app
   ```

3. **Access the application:**
   Open your web browser and go to: `http://localhost:8501`

### Container Management

**Stop the container:**
```bash
docker stop pvd-steganography
```

**Start existing container:**
```bash
docker start pvd-steganography
```

**Remove container:**
```bash
docker rm pvd-steganography
```

**View logs:**
```bash
docker logs pvd-steganography
```

**Update and rebuild:**
```bash
# Stop current container
docker stop $(docker ps -q --filter ancestor=pvd-app) 2>/dev/null || true

# Rebuild image
docker build -t pvd-app .

# Run new container
docker run -d --name pvd-steganography -p 8501:8501 pvd-app
```

## 💻 Local Development Setup

### Prerequisites
- Python 3.10 or higher
- pip package manager
- Git (for cloning)

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://gitlab.com/uit-2025/informationhiding.git
   cd informationhiding
   ```

2. **Create virtual environment (recommended):**
   ```bash
   python -m venv venv
   
   # On Windows:
   venv\Scripts\activate
   
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   streamlit run app.py
   ```

5. **Access the application:**
   The app will automatically open in your browser at `http://localhost:8501`
   
   If it doesn't open automatically, manually navigate to: `http://localhost:8501`

### Troubleshooting

**Port already in use:**
```bash
streamlit run app.py --server.port 8502
```

**OpenCV installation issues:**
```bash
pip install opencv-python-headless
```

**Permission issues (Linux/macOS):**
```bash
sudo apt-get update && sudo apt-get install python3-dev
# or on macOS:
brew install python@3.10
```

**Test the installation:**
```bash
python pvd_lib.py  # Test standard PVD
python pvd_lib_custom.py  # Test custom PVD
```

## 🎯 How to Use

### Algorithm Selection

Choose between two PVD implementations in the sidebar:
- **Standard PVD**: Traditional implementation with R,G,B processing order
- **Custom PVD**: Alternative algorithm with B,R,G processing and different range table

### Embedding a Message

1. **Select Algorithm**: Choose your preferred PVD implementation from the sidebar
2. **Upload Image**: Click "Choose an image file" and select your cover image (PNG, JPG, JPEG, or BMP)
3. **Enter Message**: Type your secret message in the text area
4. **Set Password** (Optional): Enter a password for additional encryption security
5. **Embed**: Click the "🔒 Embed Message" button
6. **View Results**: 
   - Compare original and stego images side by side
   - See algorithm used and password protection status
   - Examine the difference heatmap
   - Check quality metrics (MSE, PSNR, pixels changed)
7. **Download**: Save the stego image for later extraction

### Extracting a Message

1. **Select Algorithm**: Choose the same algorithm that was used for embedding
2. **Upload Stego Image**: Go to the "Extract Message" tab
3. **Choose File**: Upload the image containing the hidden message
4. **Enter Password**: Input the same password used during embedding (if any)
5. **Extract**: Click "🔓 Extract Message"
6. **View Result**: The hidden message will be displayed with extraction details

### Password Protection

- **Encryption**: Uses AES encryption via Fernet (cryptography library)
- **Key Derivation**: SHA256 hash of password creates encryption key
- **Security**: Messages are encrypted before embedding, adding extra protection
- **Compatibility**: Must use same password for embedding and extraction

## 🔬 Technical Details

### PVD Algorithm

The Pixel Value Differencing technique works by:

1. **Pixel Pairing**: Dividing the image into consecutive pixel pairs
2. **Difference Calculation**: Computing the absolute difference between pixel values
3. **Capacity Determination**: Using predefined ranges to determine embedding capacity:
   - Range 0-7: 3 bits
   - Range 8-15: 3 bits
   - Range 16-31: 4 bits
   - Range 32-63: 5 bits
   - Range 64-127: 6 bits
   - Range 128-255: 7 bits
4. **Message Embedding**: Modifying pixel values to encode secret bits
5. **Boundary Checking**: Ensuring modified pixels stay within [0, 255] range

### Key Components

- **`pvd_lib.py`**: Standard PVD implementation
  - Range table: 0-7 (3 bits), 8-15 (3 bits), 16-31 (4 bits), etc.
  - RGB channel processing order
  - Password encryption with Fernet
  - Comprehensive error handling and validation

- **`pvd_lib_custom.py`**: Custom PVD implementation
  - Different range table: 0-3 (2 bits), 4-11 (3 bits), 12-23 (4 bits), etc.
  - BGR channel processing order for comparison
  - Alternative embedding pattern
  - Same password encryption system

- **`app.py`**: Streamlit web interface
  - Algorithm selection dropdown
  - Password input fields for encryption/decryption
  - Real-time image processing and comparison
  - Visual analytics and quality metrics
  - Responsive layout with custom CSS

## 📊 Quality Metrics

 The application provides several metrics to evaluate steganography quality:

- **MSE (Mean Square Error)**: Average squared differences between original and stego images
- **PSNR (Peak Signal-to-Noise Ratio)**: Quality measure in decibels (higher is better)
- **Pixels Changed**: Percentage of pixels modified during embedding

## 🐳 Docker Configuration

 The Dockerfile is optimized for production deployment:

- **Base Image**: `python:3.10-slim` for minimal size
- **System Dependencies**: OpenCV and graphics libraries
- **Health Check**: Automatic container health monitoring
- **Environment Variables**: Streamlit configuration for headless operation
- **Port**: Exposes port 8501 for web access

## 🛠️ Development

### Testing the Library

You can test the PVD library directly:

```bash
python pvd_lib.py
```

This will run a simple test with a randomly generated image.

### Dependencies

- **numpy**: Numerical operations and image handling
- **opencv-python**: Image processing
- **matplotlib**: Heatmap visualization
- **streamlit**: Web interface framework
- **Pillow**: Image format support
- **cryptography**: Password-based encryption (Fernet)

## 🎨 Screenshots

*Note: Add screenshots of your application here when you have them*

## 🤝 Contributing

Contributions are welcome! Please feel free to submit issues, feature requests, or pull requests.

### Development Guidelines

1. Follow PEP 8 style guidelines
2. Add comments for complex algorithms
3. Include error handling for edge cases
4. Test your changes thoroughly

## 📝 License

This project is open source. Please check the license file for details.

## 🎓 Educational Purpose

This project is designed for educational purposes to demonstrate:
- Steganography concepts and implementation
- Modern Python web application development
- Docker containerization
- Image processing techniques

## ⚠️ Disclaimer

This tool is for educational and research purposes. Please ensure you comply with all applicable laws and regulations when using steganography techniques.

---

**Made with ❤️ using Python, Streamlit, and Docker**

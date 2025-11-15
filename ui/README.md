# Steganography Tool - User Interface

Modern React-based web interface for the PVD (Pixel Value Differencing) Steganography Tool.

## Features

-   **Modern UI**: Built with React, TypeScript, and Tailwind CSS
-   **Responsive Design**: Works seamlessly on desktop and mobile devices
-   **Real-time API Integration**: Direct communication with FastAPI backend
-   **Dual Algorithms**: Support for both Standard and Custom PVD algorithms
-   **File Management**: Drag-and-drop image upload with preview
-   **Quality Metrics**: Visual display of encoding statistics (MSE, PSNR, etc.)
-   **Error Handling**: Comprehensive error handling with toast notifications
-   **Dark/Light Theme**: Built-in theme switching capability

## Technology Stack

-   **Frontend Framework**: React 18 with TypeScript
-   **UI Components**: Shadcn/ui (Radix UI primitives)
-   **Styling**: Tailwind CSS with custom design system
-   **Build Tool**: Vite
-   **State Management**: React hooks
-   **HTTP Client**: Fetch API with custom service layer
-   **Icons**: Lucide React

## Project Structure

```
ui/
├── src/
│   ├── components/           # UI Components
│   │   ├── ui/              # Base UI components (Shadcn/ui)
│   │   ├── encode-form.tsx  # Encoding form component
│   │   ├── decode-form.tsx  # Decoding form component
│   │   └── result-modal.tsx # Results display modal
│   ├── pages/               # Page components
│   │   ├── Index.tsx        # Main application page
│   │   └── NotFound.tsx     # 404 error page
│   ├── lib/                 # Utilities and services
│   │   ├── api.ts          # API service layer
│   │   └── utils.ts        # Utility functions
│   ├── hooks/              # Custom React hooks
│   └── App.tsx             # Root application component
├── public/                 # Static assets
├── package.json           # Dependencies and scripts
├── tailwind.config.ts     # Tailwind CSS configuration
├── vite.config.ts         # Vite configuration
└── .env                   # Environment variables
```

## Setup and Installation

1. **Navigate to UI directory**:

    ```bash
    cd ui
    ```

2. **Install dependencies**:

    ```bash
    npm install
    # or
    bun install
    ```

3. **Configure environment variables**:

    - Copy `.env.example` to `.env` (if exists)
    - Set `VITE_API_URL` to your backend URL (default: `http://localhost:8000`)

4. **Start development server**:
    ```bash
    npm run dev
    # or
    bun dev
    ```

## Available Scripts

-   `npm run dev` - Start development server
-   `npm run build` - Build for production
-   `npm run build:dev` - Build in development mode
-   `npm run preview` - Preview production build
-   `npm run lint` - Run ESLint

## API Integration

The UI communicates with the FastAPI backend through the API service layer (`src/lib/api.ts`).

### Environment Configuration

Set the backend URL in `.env`:

```env
VITE_API_URL=http://localhost:8000
```

### API Endpoints Used

-   `POST /encode` - Hide message in image
-   `POST /decode` - Extract message from stego-image

## Usage

### Encoding (Hide Message)

1. Select "Encode" mode
2. Upload a cover image (PNG, JPG, JPEG, BMP)
3. Enter your secret message
4. Set an encryption key (minimum 4 characters)
5. Choose encoding algorithm (PVD Basic, Enhanced, or Adaptive)
6. Click "Encode Message"
7. Download the generated stego-image

### Decoding (Extract Message)

1. Select "Decode" mode
2. Upload a stego-image
3. Enter the encryption key used during encoding
4. Select the algorithm used during encoding
5. Click "Decode Message"
6. View and copy the extracted message

## Features in Detail

### File Upload

-   Drag-and-drop interface
-   Image preview
-   File type validation
-   Size optimization

### Form Validation

-   Real-time validation
-   Clear error messages
-   Required field indicators
-   Input format checking

### Results Display

-   High-quality image preview
-   Encoding statistics (MSE, PSNR, pixel changes)
-   Download functionality
-   Copy-to-clipboard for messages

### Error Handling

-   Network error detection
-   API error messages
-   User-friendly notifications
-   Loading states

## Customization

### Theming

The application uses a custom design system built on Tailwind CSS. You can customize:

-   Colors in `tailwind.config.ts`
-   Component styles in `src/components/ui/`
-   Global styles in `src/index.css`

### API Configuration

Modify API endpoints and request handling in `src/lib/api.ts`.

## Deployment

### Build for Production

```bash
npm run build
```

### Preview Production Build

```bash
npm run preview
```

The built files will be in the `dist/` directory, ready for deployment to any static hosting service.

## Browser Support

-   Chrome/Edge (latest)
-   Firefox (latest)
-   Safari (latest)
-   Mobile browsers (iOS Safari, Chrome Mobile)

## Development

### Adding New Components

1. Create component in `src/components/`
2. Export from appropriate index file
3. Follow existing patterns for styling and props

### State Management

The application uses React hooks for state management. For more complex state, consider adding Zustand or Redux Toolkit.

## Troubleshooting

### Common Issues

1. **API Connection Errors**

    - Check if backend is running on correct port
    - Verify CORS configuration in backend
    - Check `VITE_API_URL` in `.env`

2. **Build Errors**

    - Clear node_modules and reinstall dependencies
    - Check TypeScript errors with `npm run lint`

3. **Styling Issues**
    - Ensure Tailwind CSS is properly configured
    - Check for conflicting CSS classes

## Contributing

1. Follow the existing code style
2. Use TypeScript for type safety
3. Add proper error handling
4. Test on multiple devices and browsers
5. Update documentation for new features

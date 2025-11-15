export interface Algorithm {
    name: string;
    description: string;
    ranges: string;
    channel_order: string;
}

export interface AlgorithmsResponse {
    algorithms: {
        standard: Algorithm;
        custom: Algorithm;
    };
}

export interface EncodeRequest {
    image: File;
    message: string;
    encrypt_key: string;
    algorithm: string;
    password?: string;
}

export interface DecodeRequest {
    image: File;
    encrypt_key: string;
    algorithm: string;
    password?: string;
}

export interface EncodeResponse {
    stego_image_base64: string;
    statistics: {
        mse: number;
        psnr: number;
        pixels_changed_percentage: number;
        total_pixels: number;
        changed_pixels: number;
    };
    success: boolean;
    message: string;
}

export interface DecodeResponse {
    extracted_message: string;
    success: boolean;
    message: string;
}

export interface AnalyzeResponse {
    success: boolean;
    message: string;
    basic_info: {
        filename: string;
        file_size: string;
        file_size_mb: number;
        hash_md5: string;
        image_size: string;
        channels: number;
        total_pixels: number;
        file_type: string;
    };
    rgb_histogram: {
        red: number[];
        green: number[];
        blue: number[];
        bins: number[];
    };
    pixel_matrix: {
        matrix: number[][];
        sample_size: {
            height: number;
            width: number;
        };
        full_size: {
            height: number;
            width: number;
        };
    };
    pixel_statistics: {
        pixel_min_values: {
            red: number;
            green: number;
            blue: number;
        };
        pixel_max_values: {
            red: number;
            green: number;
            blue: number;
        };
        pixel_mean_values: {
            red: number;
            green: number;
            blue: number;
        };
    };
    steganography_analysis: {
        suspicious_score: number;
        risk_level: string;
        conclusion: string;
        warnings: string[];
        detailed_analysis: {
            lsb_analysis: any;
            entropy_analysis: any;
            chi_square_test: any;
            pixel_variance: any;
        };
    };
}

class ApiService {
    private async makeRequest<T>(endpoint: string, formData: FormData): Promise<T> {
        const response = await fetch(`${'/api'}${endpoint}`, {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: 'Unknown error occurred' }));
            throw new Error(error.detail || error.message || `HTTP ${response.status}: ${response.statusText}`);
        }

        return response.json();
    }

    async encodeMessage(data: EncodeRequest): Promise<EncodeResponse> {
        const formData = new FormData();
        formData.append('image', data.image);
        formData.append('message', data.message);
        formData.append('encrypt_key', data.encrypt_key);
        formData.append('algorithm', data.algorithm);
        if (data.password) {
            formData.append('password', data.password);
        }

        return this.makeRequest<EncodeResponse>('/encode', formData);
    }

    async decodeMessage(data: DecodeRequest): Promise<DecodeResponse> {
        const formData = new FormData();
        formData.append('stego_image', data.image);
        formData.append('encrypt_key', data.encrypt_key);
        formData.append('algorithm', data.algorithm);
        if (data.password) {
            formData.append('password', data.password);
        }

        return this.makeRequest<DecodeResponse>('/decode', formData);
    }

    async getAlgorithms(): Promise<AlgorithmsResponse> {
        const response = await fetch(`/api/algorithms`);

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        return response.json();
    }

    async analyzeImage(image: File): Promise<AnalyzeResponse> {
        const formData = new FormData();
        formData.append('image', image);

        const response = await fetch(`/api/analyze`, {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        return response.json();
    }
}

export const apiService = new ApiService();

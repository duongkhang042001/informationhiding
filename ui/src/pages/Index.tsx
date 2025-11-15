import React, { useState } from "react";
import { ModeToggle } from "@/components/ui/mode-toggle";
import { EncodeForm } from "@/components/encode-form";
import { DecodeForm } from "@/components/decode-form";
import { ShowInfo } from "@/components/show-info";
import { ResultModal } from "@/components/result-modal";
import { Shield, Zap } from "lucide-react";
import { useToast } from "@/hooks/use-toast";
import { apiService } from "@/lib/api";

const Index = () => {
  const [mode, setMode] = useState<"encode" | "decode" | "info">("encode");
  const [isResultModalOpen, setIsResultModalOpen] = useState(false);
  const [result, setResult] = useState<any>(null);
  const { toast } = useToast();

  const handleEncode = async (data: {
    image: File;
    message: string;
    encrypt_key: string;
    mode: string;
    password?: string;
  }) => {
    try {
      console.log("Starting encode with data:", {
        imageSize: data.image.size,
        messageLength: data.message.length,
        mode: data.mode,
      });

      const result = await apiService.encodeMessage({
        image: data.image,
        message: data.message,
        encrypt_key: data.encrypt_key,
        algorithm: data.mode,
        password: data.password,
      });

      setResult({
        type: "encode",
        stegoImage: `data:image/png;base64,${result.stego_image_base64}`,
        method: data.mode,
        key: data.encrypt_key,
        password: data.password,
        stats: result.statistics,
      });
      setIsResultModalOpen(true);
    } catch (error) {
      console.error("Encoding error:", error);
      toast({
        title: "Mã hóa thất bại",
        description:
          error instanceof Error
            ? error.message
            : "Đã xảy ra lỗi trong quá trình mã hóa. Vui lòng thử lại.",
        variant: "destructive",
      });
    }
  };

  const handleDecode = async (data: {
    image: File;
    encrypt_key: string;
    algorithm: string;
    password?: string;
  }) => {
    try {
      const result = await apiService.decodeMessage({
        image: data.image,
        encrypt_key: data.encrypt_key,
        algorithm: data.algorithm,
        password: data.password,
      });

      setResult({
        type: "decode",
        message: result.extracted_message,
      });
      setIsResultModalOpen(true);
    } catch (error: any) {
      console.error("Decoding error:", error);
      toast({
        title: "Giải mã thất bại",
        description:
          error.message ||
          "Đã xảy ra lỗi trong quá trình giải mã. Vui lòng kiểm tra dữ liệu đầu vào và thử lại.",
        variant: "destructive",
      });
    }
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <div className="border-b border-border/50 bg-gradient-surface">
        <div className="container mx-auto px-4 py-8">
          <div className="text-center mb-8">
            <div className="flex flex-col items-center mb-6">
              <img
                src="/Logo_Steganography.svg"
                alt="Logo"
                className="h-32 w-32 object-contain shadow-glow"
              />
              <h1 className="mt-4 text-4xl font-bold bg-gradient-primary bg-clip-text text-transparent">
                Công cụ Steganography
              </h1>
            </div>
            <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
              Thuật toán PVD nâng cao cho việc ẩn và trích xuất tin nhắn bảo mật
            </p>
          </div>

          {/* Mode Selection */}
          <div className="text-center mb-8">
            <h2 className="text-2xl font-semibold mb-6 text-foreground">
              Bạn muốn làm gì?
            </h2>
            <ModeToggle mode={mode} onModeChange={setMode} />
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="container mx-auto px-4 py-12">
        <div className="max-w-6xl mx-auto">
          {/* Feature Badge */}
          <div className="flex justify-center mb-8">
            <div className="inline-flex items-center gap-2 px-4 py-2 bg-accent/20 text-accent rounded-full border border-accent/30">
              <Zap className="h-4 w-4" />
              <span className="text-sm font-medium">
                Được hỗ trợ bởi thuật toán PVD
              </span>
            </div>
          </div>
          {/* Forms */}
          {mode === "encode" && <EncodeForm onEncode={handleEncode} />}
          {mode === "decode" && <DecodeForm onDecode={handleDecode} />}
          {mode === "info" && <ShowInfo />}
        </div>
      </div>

      {/* Result Modal */}
      <ResultModal
        isOpen={isResultModalOpen}
        onClose={() => setIsResultModalOpen(false)}
        result={result}
      />
    </div>
  );
};

export default Index;

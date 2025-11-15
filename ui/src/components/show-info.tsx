import React, { useState } from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { FileUpload } from "@/components/ui/file-upload";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/hooks/use-toast";
import { Search, Info, AlertTriangle, CheckCircle } from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
import { apiService, AnalyzeResponse } from "@/lib/api";

/**
 * Kiểu dữ liệu cho 1 bin histogram 
 */
type HistBin = { bin: number; value: number };

interface AnalysisResult {
  basic_info: {
    filename: string;
    file_size: string;
    file_size_mb: number;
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
    pixel_min_values: { red: number; green: number; blue: number };
    pixel_max_values: { red: number; green: number; blue: number };
    pixel_mean_values: { red: number; green: number; blue: number };
  };
  steganography_analysis: {
    suspicious_score: number;
    risk_level: string;
    conclusion: string;
    warnings: string[];
  };
  previewUrl: string; // Ảnh preview để hiển thị trên modal
}

export const ShowInfo: React.FC = () => {
  const { toast } = useToast();

  const [image, setImage] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string>("");
  const [imageInfo, setImageInfo] = useState<{
    name: string;
    sizeKB: string;
    width?: number;
    height?: number;
  } | null>(null);

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isResultOpen, setIsResultOpen] = useState(false);
  const [result, setResult] = useState<AnalysisResult | null>(null);

  // --- Handlers (giống encode/decode) ---

  const handleImageSelect = (file: File) => {
    setImage(file);
    setResult(null);
    setIsResultOpen(false);

    const reader = new FileReader();
    reader.onload = (e) => {
      const url = e.target?.result as string;
      setImagePreview(url);

      // Lấy kích thước
      const img = new Image();
      img.onload = () => {
        setImageInfo({
          name: file.name,
          sizeKB: (file.size / 1024).toFixed(2),
          width: img.width,
          height: img.height,
        });
      };
      img.src = url;
    };
    reader.readAsDataURL(file);

    if (errors.image) setErrors((prev) => ({ ...prev, image: "" }));
  };

  const clearImagePreview = () => {
    setImage(null);
    setImagePreview("");
    setImageInfo(null);
    setResult(null);
    setIsResultOpen(false);
  };

  const validate = () => {
    const newErrors: Record<string, string> = {};
    if (!image) newErrors.image = "Vui lòng chọn một hình ảnh để phân tích";
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  // --- Phân tích ảnh bằng API ---
  const analyzeImage = async (
    file: File,
    previewUrl: string,
  ): Promise<AnalysisResult> => {
    try {
      const response = await apiService.analyzeImage(file);

      if (!response.success) {
        throw new Error(response.message || "Phân tích thất bại");
      }

      return {
        ...response,
        previewUrl,
      };
    } catch (error) {
      console.error("Error analyzing image:", error);
      throw error;
    }
  };

  const handleAnalyze = async () => {
    if (!validate() || !image || !imagePreview) return;

    setIsAnalyzing(true);
    try {
      const res = await analyzeImage(image, imagePreview);
      setResult(res);
      setIsResultOpen(true);
    } catch (err: any) {
      console.error(err);
      toast({
        title: "Phân tích thất bại",
        description:
          err?.message || "Đã xảy ra lỗi trong quá trình phân tích hình ảnh.",
        variant: "destructive",
      });
    } finally {
      setIsAnalyzing(false);
    }
  };

  return (
    <>
      <div className="grid lg:grid-cols-2 gap-8">
        {/* Upload giống encode/decode */}
        <Card className="bg-gradient-surface border-border/50 shadow-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Info className="h-5 w-5 text-primary" />
              Hình ảnh cần kiểm tra
            </CardTitle>
          </CardHeader>
          <CardContent>
            <FileUpload
              onFileSelect={handleImageSelect}
              preview={imagePreview}
              onClearPreview={clearImagePreview}
            />
            {errors.image && (
              <div className="mt-2 text-sm text-destructive">
                {errors.image}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Thông tin & nút phân tích (phong cách giống 2 form kia) */}
        <Card className="bg-gradient-surface border-border/50 shadow-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Search className="h-5 w-5 text-primary" />
              Thông tin & Phân tích
            </CardTitle>
          </CardHeader>
          <CardContent>
            {imageInfo ? (
              <div className="space-y-3">
                <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                  <p className="text-sm text-muted-foreground">Tên tệp</p>
                  <p className="font-medium text-foreground break-all">
                    {imageInfo.name}
                  </p>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                    <p className="text-sm text-muted-foreground">Kích thước</p>
                    <p className="font-medium text-foreground">
                      {imageInfo.sizeKB} KB
                    </p>
                  </div>
                  <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                    <p className="text-sm text-muted-foreground">
                      Kích thước ảnh
                    </p>
                    <p className="font-medium text-foreground">
                      {imageInfo.width && imageInfo.height
                        ? `${imageInfo.width} × ${imageInfo.height}px`
                        : "Đang đọc..."}
                    </p>
                  </div>
                </div>

                <Button
                  onClick={handleAnalyze}
                  disabled={isAnalyzing}
                  className="w-full mt-4 bg-gradient-primary hover:opacity-90 text-primary-foreground font-semibold py-3 shadow-primary transition-all duration-300 hover:shadow-glow disabled:opacity-50"
                >
                  {isAnalyzing ? (
                    <>
                      <span className="mr-2 inline-block h-4 w-4 animate-spin rounded-full border-2 border-transparent border-b-current" />
                      Đang phân tích...
                    </>
                  ) : (
                    <>
                      <Search className="h-4 w-4 mr-2" />
                      Phân tích ảnh
                    </>
                  )}
                </Button>
              </div>
            ) : (
              <p className="text-muted-foreground">
                Vui lòng tải lên một hình ảnh để xem chi tiết và bắt đầu phân
                tích.
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Modal kết quả phân tích (độc lập, không ảnh hưởng ResultModal cũ) */}
      {result && (
        <Dialog open={isResultOpen} onOpenChange={setIsResultOpen}>
          <DialogContent className="max-w-4xl bg-card border-border shadow-card max-h-[90vh] overflow-y-scroll scrollbar-hide">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2 text-xl">
                {result.steganography_analysis.risk_level === "Cao" ? (
                  <AlertTriangle className="h-6 w-6 text-destructive" />
                ) : (
                  <CheckCircle className="h-6 w-6 text-success" />
                )}
                Kết quả phân tích ảnh
              </DialogTitle>
            </DialogHeader>

            <div className="space-y-6">
              {/* Thông tin tổng quan */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <StatBox label="Tên tệp" value={result.basic_info.filename} mono />
                <StatBox label="Kích thước" value={result.basic_info.file_size} />
                <StatBox
                  label="Kích thước ảnh"
                  value={result.basic_info.image_size}
                />
                <StatBox
                  label="Điểm nghi ngờ"
                  value={`${result.steganography_analysis.suspicious_score}/100`}
                />
              </div>

              {/* Biểu đồ RGB */}
              <div className="space-y-3">
                <h3 className="text-lg font-semibold text-foreground">
                  Biểu đồ màu (RGB)
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <ChartBox
                    title="Red"
                    color="#ef4444"
                    data={result.rgb_histogram.red.map((value, index) => ({
                      bin: result.rgb_histogram.bins[index] || index * 8,
                      value,
                    }))}
                  />
                  <ChartBox
                    title="Green"
                    color="#22c55e"
                    data={result.rgb_histogram.green.map((value, index) => ({
                      bin: result.rgb_histogram.bins[index] || index * 8,
                      value,
                    }))}
                  />
                  <ChartBox
                    title="Blue"
                    color="#3b82f6"
                    data={result.rgb_histogram.blue.map((value, index) => ({
                      bin: result.rgb_histogram.bins[index] || index * 8,
                      value,
                    }))}
                  />
                </div>
              </div>

              {/* Ma trận điểm ảnh (minh hoạ) */}
              <div className="space-y-3">
                <h3 className="text-lg font-semibold text-foreground">
                  Ma trận điểm ảnh (minh hoạ)
                </h3>
                <div className="rounded-lg border border-border/50 bg-muted/30 p-3">
                  <PixelMatrix matrix={result.pixel_matrix.matrix} />
                </div>
              </div>

              {/* Thống kê pixel */}
              <div className="space-y-3">
                <h3 className="text-lg font-semibold text-foreground">
                  Thống kê pixel
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                    <p className="text-sm text-muted-foreground">Giá trị trung bình</p>
                    <p className="font-medium text-foreground">
                      R: {result.pixel_statistics.pixel_mean_values.red.toFixed(1)} |{" "}
                      G: {result.pixel_statistics.pixel_mean_values.green.toFixed(1)} |{" "}
                      B: {result.pixel_statistics.pixel_mean_values.blue.toFixed(1)}
                    </p>
                  </div>
                  <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                    <p className="text-sm text-muted-foreground">Giá trị tối thiểu</p>
                    <p className="font-medium text-foreground">
                      R: {result.pixel_statistics.pixel_min_values.red} |{" "}
                      G: {result.pixel_statistics.pixel_min_values.green} |{" "}
                      B: {result.pixel_statistics.pixel_min_values.blue}
                    </p>
                  </div>
                  <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                    <p className="text-sm text-muted-foreground">Giá trị tối đa</p>
                    <p className="font-medium text-foreground">
                      R: {result.pixel_statistics.pixel_max_values.red} |{" "}
                      G: {result.pixel_statistics.pixel_max_values.green} |{" "}
                      B: {result.pixel_statistics.pixel_max_values.blue}
                    </p>
                  </div>
                </div>
              </div>

              {/* Cảnh báo */}
              {result.steganography_analysis.warnings.length > 0 && (
                <div className="space-y-2">
                  <h3 className="text-lg font-semibold text-foreground">
                    Cảnh báo phát hiện
                  </h3>
                  <div className="space-y-2">
                    {result.steganography_analysis.warnings.map((warning, index) => (
                      <div
                        key={index}
                        className="p-3 bg-yellow-500/10 border border-yellow-500/50 rounded-lg flex items-center gap-2"
                      >
                        <AlertTriangle className="w-4 h-4 text-yellow-500" />
                        <span className="text-sm">{warning}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Kết luận */}
              <div className="space-y-2">
                <h3 className="text-lg font-semibold text-foreground">
                  Kết luận
                </h3>
                <div
                  className={`p-4 rounded-lg border-2 ${result.steganography_analysis.risk_level === "Cao"
                      ? "bg-destructive/10 border-destructive/50"
                      : result.steganography_analysis.risk_level === "Trung bình"
                        ? "bg-yellow-500/10 border-yellow-500/50"
                        : "bg-green-500/10 border-green-500/50"
                    }`}
                >
                  <div className="flex items-center gap-3">
                    {result.steganography_analysis.risk_level === "Cao" ? (
                      <AlertTriangle className="w-6 h-6 text-destructive" />
                    ) : result.steganography_analysis.risk_level === "Trung bình" ? (
                      <AlertTriangle className="w-6 h-6 text-yellow-500" />
                    ) : (
                      <CheckCircle className="w-6 h-6 text-green-500" />
                    )}
                    <div>
                      <p className="font-medium">
                        {result.steganography_analysis.conclusion}
                      </p>
                      <p className="text-sm text-muted-foreground">
                        Mức độ rủi ro: {result.steganography_analysis.risk_level}
                        (Điểm: {result.steganography_analysis.suspicious_score}/100)
                      </p>
                    </div>
                  </div>
                </div>
              </div>

              {/* Hành động */}
              <div className="flex gap-3 pt-2">
                <Badge
                  variant="secondary"
                  className={
                    result.steganography_analysis.risk_level === "Cao"
                      ? "bg-destructive/20 text-destructive"
                      : result.steganography_analysis.risk_level === "Trung bình"
                        ? "bg-yellow-500/20 text-yellow-600"
                        : "bg-success/20 text-success"
                  }
                >
                  Mức độ: {result.steganography_analysis.risk_level}
                </Badge>
                <div className="ml-auto">
                  <Button
                    variant="outline"
                    onClick={() => setIsResultOpen(false)}
                  >
                    Đóng
                  </Button>
                </div>
              </div>
            </div>
          </DialogContent>
        </Dialog>
      )}
    </>
  );
};

/** Ô thống kê nhỏ trong modal */
const StatBox = ({
  label,
  value,
  mono = false,
}: {
  label: string;
  value: string;
  mono?: boolean;
}) => (
  <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
    <p className="text-sm text-muted-foreground">{label}</p>
    <p
      className={`font-medium text-foreground ${mono ? "font-mono break-all" : ""}`}
    >
      {value}
    </p>
  </div>
);

/** Hộp biểu đồ thanh (Recharts) */
const ChartBox = ({
  title,
  color,
  data,
}: {
  title: string;
  color: string;
  data: HistBin[];
}) => (
  <div className="bg-secondary/50 p-4 rounded-lg">
    <h4 className="text-sm font-medium mb-2" style={{ color }}>
      {title}
    </h4>
    <div className="h-32">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data}>
          <XAxis dataKey="bin" hide />
          <YAxis hide />
          <Tooltip />
          <Bar dataKey="value" fill={color} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  </div>
);

/** Ma trận điểm ảnh 16x16 (minh hoạ) */
const PixelMatrix = ({ matrix }: { matrix: number[][] }) => {
  // Render lưới 16x16, mỗi ô là 1 pixel grayscale
  return (
    <div
      className="grid"
      style={{
        gridTemplateColumns: `repeat(${matrix[0]?.length || 16}, minmax(0, 1fr))`,
        gap: 2,
      }}
    >
      {matrix.flatMap((row, y) =>
        row.map((v, x) => (
          <div
            key={`${x}-${y}`}
            className="h-5 rounded"
            title={`(${x},${y}) = ${v}`}
            style={{
              backgroundColor: `rgb(${v}, ${v}, ${v})`,
            }}
          />
        )),
      )}
    </div>
  );
};

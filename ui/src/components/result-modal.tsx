import React from 'react';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Download, Copy, X, CheckCircle, FileText } from 'lucide-react';
import { useToast } from '@/hooks/use-toast';

interface EncodeResult {
  type: 'encode';
  stegoImage: string;
  method: string;
  key: string;
  stats?: {
    mse: number;
    psnr: number;
    pixels_changed_percentage: number;
    total_pixels: number;
    changed_pixels: number;
  };
}

interface DecodeResult {
  type: 'decode';
  message: string;
}

interface ResultModalProps {
  isOpen: boolean;
  onClose: () => void;
  result: EncodeResult | DecodeResult | null;
}

export const ResultModal: React.FC<ResultModalProps> = ({
  isOpen,
  onClose,
  result
}) => {
  const { toast } = useToast();

  const handleDownload = () => {
    if (result?.type === 'encode') {
      const link = document.createElement('a');
      link.href = result.stegoImage;
      link.download = 'stego-image.png';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      toast({
        title: "Bắt đầu tải xuống",
        description: "Hình ảnh stego của bạn đang được tải xuống.",
      });
    }
  };

  const handleCopyMessage = async () => {
    if (result?.type === 'decode') {
      try {
        await navigator.clipboard.writeText(result.message);
        toast({
          title: "Đã sao chép tin nhắn",
          description: "Tin nhắn đã được giải mã và sao chép vào clipboard.",
        });
      } catch (error) {
        // Fallback for browsers that don't support clipboard API or when it fails
        const textArea = document.createElement('textarea');
        textArea.value = result.message;
        textArea.style.position = 'fixed';
        textArea.style.left = '-999999px';
        textArea.style.top = '-999999px';
        document.body.appendChild(textArea);
        textArea.focus();
        textArea.select();

        try {
          document.execCommand('copy');
          toast({
            title: "Đã sao chép tin nhắn",
            description: "Tin nhắn đã được giải mã và sao chép vào clipboard.",
          });
        } catch (fallbackError) {
          toast({
            title: "Lỗi sao chép",
            description: "Không thể sao chép tin nhắn. Vui lòng sao chép thủ công.",
            variant: "destructive",
          });
        } finally {
          document.body.removeChild(textArea);
        }
      }
    }
  };

  if (!result) return null;

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-2xl bg-card border-border shadow-card">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-xl">
            <CheckCircle className="h-6 w-6 text-success" />
            {result.type === 'encode' ? 'Mã hóa hoàn thành' : 'Giải mã hoàn thành'}
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-6">
          {result.type === 'encode' ? (
            <>
              {/* Stego Image Preview */}
              <div className="space-y-3">
                <h3 className="text-lg font-semibold text-foreground">Hình ảnh Stego</h3>
                <div className="relative bg-muted/30 rounded-lg p-4 border border-border/50">
                  <img
                    src={result.stegoImage}
                    alt="Stego Image"
                    className="w-full max-h-64 object-contain rounded-md bg-background"
                  />
                  <div className="absolute top-2 right-2">
                    <Badge variant="secondary" className="bg-success/20 text-success border-success/30">
                      Đã mã hóa
                    </Badge>
                  </div>
                </div>
              </div>

              {/* Encoding Details */}
              <div className="space-y-3">
                <h3 className="text-lg font-semibold text-foreground">Chi tiết mã hóa</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                    <p className="text-sm text-muted-foreground">Phương pháp</p>
                    <p className="font-medium text-foreground">{result.method}</p>
                  </div>
                  <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                    <p className="text-sm text-muted-foreground">Khóa</p>
                    <p className="font-medium text-foreground font-mono">{'*'.repeat(result.key.length)}</p>
                  </div>
                </div>
              </div>

              {/* Statistics */}
              {result.stats && (
                <div className="space-y-3">
                  <h3 className="text-lg font-semibold text-foreground">Chỉ số chất lượng</h3>
                  <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                    <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                      <p className="text-sm text-muted-foreground">MSE</p>
                      <p className="font-medium text-foreground">{result.stats.mse}</p>
                    </div>
                    <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                      <p className="text-sm text-muted-foreground">PSNR</p>
                      <p className="font-medium text-foreground">{result.stats.psnr} dB</p>
                    </div>
                    <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                      <p className="text-sm text-muted-foreground">Pixel đã thay đổi</p>
                      <p className="font-medium text-foreground">{result.stats.pixels_changed_percentage.toFixed(2)}%</p>
                    </div>
                    <div className="p-3 bg-muted/30 rounded-lg border border-border/50">
                      <p className="text-sm text-muted-foreground">Tổng pixel</p>
                      <p className="font-medium text-foreground">{result.stats.total_pixels.toLocaleString()}</p>
                    </div>
                  </div>
                </div>
              )}

              {/* Actions */}
              <div className="flex gap-3 pt-4">
                <Button
                  onClick={handleDownload}
                  className="flex-1 bg-gradient-primary hover:opacity-90 text-primary-foreground"
                >
                  <Download className="h-4 w-4 mr-2" />
                  Tải xuống hình ảnh Stego
                </Button>
                <Button variant="outline" onClick={onClose}>
                  <X className="h-4 w-4 mr-2" />
                  Đóng
                </Button>
              </div>
            </>
          ) : (
            <>
              {/* Decoded Message */}
              <div className="space-y-3">
                <h3 className="text-lg font-semibold text-foreground flex items-center gap-2">
                  <FileText className="h-5 w-5 text-primary" />
                  Tin nhắn đã trích xuất
                </h3>
                <div className="p-4 bg-muted/30 rounded-lg border border-border/50 min-h-[120px]">
                  <div className="flex justify-between items-start mb-2">
                    <Badge variant="secondary" className="bg-success/20 text-success border-success/30">
                      Giải mã thành công
                    </Badge>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={handleCopyMessage}
                      className="hover:bg-muted/50"
                    >
                      <Copy className="h-4 w-4" />
                    </Button>
                  </div>
                  <p className="text-foreground whitespace-pre-wrap break-words leading-relaxed">
                    {result.message}
                  </p>
                </div>
              </div>

              {/* Actions */}
              <div className="flex gap-3 pt-4">
                <Button
                  onClick={handleCopyMessage}
                  className="flex-1 bg-gradient-primary hover:opacity-90 text-primary-foreground"
                >
                  <Copy className="h-4 w-4 mr-2" />
                  Sao chép tin nhắn
                </Button>
                <Button variant="outline" onClick={onClose}>
                  <X className="h-4 w-4 mr-2" />
                  Đóng
                </Button>
              </div>
            </>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
};
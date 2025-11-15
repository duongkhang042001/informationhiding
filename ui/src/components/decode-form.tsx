import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { FileUpload } from '@/components/ui/file-upload';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Lock, Search, AlertCircle, Loader2, Info } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { apiService, type Algorithm, type AlgorithmsResponse } from '@/lib/api';

interface DecodeFormProps {
  onDecode: (data: {
    image: File;
    encrypt_key: string;
    algorithm: string;
    password?: string;
  }) => Promise<void>;
}

export const DecodeForm: React.FC<DecodeFormProps> = ({ onDecode }) => {
  const [image, setImage] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string>('');
  const [encrypt_key, setEncryptKey] = useState('');
  const [password, setPassword] = useState('');
  const [algorithm, setAlgorithm] = useState('standard');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isLoading, setIsLoading] = useState(false);
  const [algorithms, setAlgorithms] = useState<AlgorithmsResponse | null>(null);
  const [selectedAlgorithm, setSelectedAlgorithm] = useState<Algorithm | null>(null);

  useEffect(() => {
    const fetchAlgorithms = async () => {
      try {
        const data = await apiService.getAlgorithms();
        setAlgorithms(data);
        // Set default algorithm info
        setSelectedAlgorithm(data.algorithms.standard);
      } catch (error) {
        console.error('Failed to fetch algorithms:', error);
      }
    };

    fetchAlgorithms();
  }, []);

  const handleImageSelect = (file: File) => {
    setImage(file);
    const reader = new FileReader();
    reader.onload = (e) => {
      setImagePreview(e.target?.result as string);
    };
    reader.readAsDataURL(file);

    if (errors.image) {
      setErrors(prev => ({ ...prev, image: '' }));
    }
  };

  const clearImagePreview = () => {
    setImage(null);
    setImagePreview('');
  };

  const validateForm = () => {
    const newErrors: Record<string, string> = {};

    if (!image) {
      newErrors.image = 'Vui lòng chọn hình ảnh stego để giải mã';
    }
    if (encrypt_key && encrypt_key.length < 4) {
      newErrors.encrypt_key = 'Khóa mã hóa phải có ít nhất 4 ký tự';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (validateForm() && image) {
      setIsLoading(true);
      try {
        await onDecode({ image, encrypt_key, algorithm, password });
      } catch (error) {
        console.error('Error during decoding:', error);
      } finally {
        setIsLoading(false);
      }
    }
  };

  return (
    <div className="grid lg:grid-cols-2 gap-8">
      {/* Image Upload Section */}
      <Card className="bg-gradient-surface border-border/50 shadow-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Search className="h-5 w-5 text-primary" />
            Hình ảnh Stego
          </CardTitle>
        </CardHeader>
        <CardContent>
          <FileUpload
            onFileSelect={handleImageSelect}
            preview={imagePreview}
            onClearPreview={clearImagePreview}
          />
          {errors.image && (
            <div className="flex items-center gap-2 mt-2 text-destructive text-sm">
              <AlertCircle className="h-4 w-4" />
              {errors.image}
            </div>
          )}
          <div className="mt-4 p-3 bg-muted/30 rounded-lg border border-border/50">
            <p className="text-sm text-muted-foreground">
              <strong>Lưu ý:</strong> Tải lên hình ảnh có chứa tin nhắn ẩn mà bạn muốn trích xuất.
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Decoding Parameters Section */}
      <Card className="bg-gradient-surface border-border/50 shadow-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Lock className="h-5 w-5 text-primary" />
            Thông số giải mã
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            <div className="space-y-2">
              <Label htmlFor="decode-encrypt-key" className="text-foreground font-medium flex items-center gap-2">
                <Lock className="h-4 w-4" />
                Khóa mã hóa
              </Label>
              <Input
                id="decode-encrypt-key"
                type="password"
                placeholder="Nhập khóa mã hóa đã sử dụng để mã hóa"
                value={encrypt_key}
                onChange={(e) => {
                  setEncryptKey(e.target.value);
                  if (errors.encrypt_key) setErrors(prev => ({ ...prev, encrypt_key: '' }));
                }}
                className="bg-input border-border focus:border-primary transition-colors"
              />
              {errors.encrypt_key && (
                <div className="flex items-center gap-2 text-destructive text-sm">
                  <AlertCircle className="h-4 w-4" />
                  {errors.encrypt_key}
                </div>
              )}
              <p className="text-xs text-muted-foreground">
                Sử dụng cùng Khóa mã hóa đã được dùng trong quá trình mã hóa
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="decode-password" className="text-foreground font-medium flex items-center gap-2">
                <Lock className="h-4 w-4" />
                Mật khẩu bổ sung (Tùy chọn)
              </Label>
              <Input
                id="decode-password"
                type="password"
                placeholder="Mật khẩu bổ sung nếu đã sử dụng khi mã hóa (để trống nếu không dùng)"
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                }}
                className="bg-input border-border focus:border-primary transition-colors"
              />
              <p className="text-xs text-muted-foreground">
                Chỉ điền nếu bạn đã sử dụng mật khẩu bổ sung trong quá trình mã hóa
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="algorithm" className="text-foreground font-medium">Thuật toán giải mã</Label>
              <Select value={algorithm} onValueChange={(value) => {
                setAlgorithm(value);
                if (algorithms) {
                  setSelectedAlgorithm(algorithms.algorithms[value as keyof typeof algorithms.algorithms]);
                }
              }}>
                <SelectTrigger className="bg-input border-border focus:border-primary">
                  <SelectValue placeholder="Chọn thuật toán đã sử dụng để mã hóa" />
                </SelectTrigger>
                <SelectContent className="bg-popover border-border">
                  {algorithms && Object.entries(algorithms.algorithms).map(([key, algorithm]) => (
                    <SelectItem key={key} value={key}>{algorithm.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>

              {/* Algorithm Information Display */}
              {selectedAlgorithm && (
                <Card className="mt-3 border-border bg-muted/50">
                  <CardContent className="p-4">
                    <div className="flex items-start gap-2">
                      <Info className="h-4 w-4 text-primary mt-0.5" />
                      <div className="space-y-2 text-sm">
                        <p className="font-medium text-foreground">{selectedAlgorithm.description}</p>
                        <div className="space-y-1 text-muted-foreground">
                          <p><span className="font-medium">Dải giá trị:</span> {selectedAlgorithm.ranges}</p>
                          <p><span className="font-medium">Thứ tự kênh:</span> {selectedAlgorithm.channel_order}</p>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              )}

              <p className="text-xs text-muted-foreground">
                Phải khớp với thuật toán đã sử dụng trong quá trình mã hóa
              </p>
            </div>

            <div className="p-4 bg-accent/10 rounded-lg border border-accent/20">
              <div className="flex items-start gap-3">
                <div className="p-2 bg-accent/20 rounded-full">
                  <Search className="h-4 w-4 text-accent" />
                </div>
                <div>
                  <h4 className="font-medium text-foreground mb-1">Quá trình giải mã</h4>
                  <p className="text-sm text-muted-foreground">
                    Thuật toán PVD sẽ phân tích sự khác biệt giá trị pixel trong hình ảnh để trích xuất tin nhắn ẩn.
                  </p>
                </div>
              </div>
            </div>

            <Button
              type="submit"
              disabled={isLoading}
              className="w-full bg-gradient-primary hover:opacity-90 text-primary-foreground font-semibold py-3 shadow-primary transition-all duration-300 hover:shadow-glow disabled:opacity-50"
            >
              {isLoading ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Đang giải mã...
                </>
              ) : (
                'Giải mã tin nhắn'
              )}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
};
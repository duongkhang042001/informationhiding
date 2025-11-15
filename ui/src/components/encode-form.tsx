import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { FileUpload } from '@/components/ui/file-upload';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Lock, MessageCircle, Shield, AlertCircle, Loader2, Info } from 'lucide-react';
import { apiService, type Algorithm, type AlgorithmsResponse } from '@/lib/api';

interface EncodeFormProps {
  onEncode: (data: {
    image: File;
    message: string;
    encrypt_key: string;
    mode: string;
    password?: string;
  }) => Promise<void>;
}

export const EncodeForm: React.FC<EncodeFormProps> = ({ onEncode }) => {
  const [image, setImage] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string>('');
  const [message, setMessage] = useState('');
  const [encrypt_key, setEncryptKey] = useState('');
  const [password, setPassword] = useState('');
  const [mode, setMode] = useState('');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isLoading, setIsLoading] = useState(false);
  const [algorithms, setAlgorithms] = useState<AlgorithmsResponse | null>(null);
  const [selectedAlgorithm, setSelectedAlgorithm] = useState<Algorithm | null>(null);

  useEffect(() => {
    const fetchAlgorithms = async () => {
      try {
        const data = await apiService.getAlgorithms();
        setAlgorithms(data);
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
      newErrors.image = 'Vui lòng chọn một hình ảnh để mã hóa';
    }
    if (!message.trim()) {
      newErrors.message = 'Vui lòng nhập tin nhắn bí mật';
    }
    if (encrypt_key && encrypt_key.length < 4) {
      newErrors.encrypt_key = 'Khóa mã hóa phải có ít nhất 4 ký tự';
    }
    if (!mode) {
      newErrors.mode = 'Vui lòng chọn chế độ mã hóa';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (validateForm() && image) {
      setIsLoading(true);
      try {
        await onEncode({ image, message, encrypt_key, mode, password });
      } catch (error) {
        console.error('Error during encoding:', error);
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
            <Shield className="h-5 w-5 text-primary" />
            Hình ảnh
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
        </CardContent>
      </Card>

      {/* Encoding Parameters Section */}
      <Card className="bg-gradient-surface border-border/50 shadow-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <MessageCircle className="h-5 w-5 text-primary" />
            Thông số mã hóa
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            <div className="space-y-2">
              <Label htmlFor="message" className="text-foreground font-medium">Tin nhắn bí mật</Label>
              <Textarea
                id="message"
                placeholder="Nhập tin nhắn bí mật của bạn ở đây..."
                value={message}
                onChange={(e) => {
                  setMessage(e.target.value);
                  if (errors.message) setErrors(prev => ({ ...prev, message: '' }));
                }}
                className="min-h-[100px] bg-input border-border focus:border-primary transition-colors"
                rows={4}
              />
              {errors.message && (
                <div className="flex items-center gap-2 text-destructive text-sm">
                  <AlertCircle className="h-4 w-4" />
                  {errors.message}
                </div>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="encrypt_key" className="text-foreground font-medium flex items-center gap-2">
                <Lock className="h-4 w-4" />
                Khóa mã hóa (Mã hóa tin nhắn)
              </Label>
              <Input
                id="encrypt_key"
                type="password"
                placeholder="Nhập khóa mã hóa cho tin nhắn (tối thiểu 4 ký tự)"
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
                Khóa này mã hóa tin nhắn của bạn trước khi ẩn vào hình ảnh. Hãy giữ an toàn!
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="password" className="text-foreground font-medium flex items-center gap-2">
                <Shield className="h-4 w-4" />
                Mật khẩu bổ sung (Tùy chọn)
              </Label>
              <Input
                id="password"
                type="password"
                placeholder="Mật khẩu bổ sung tùy chọn cho lớp PVD (để trống nếu không cần)"
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                }}
                className="bg-input border-border focus:border-primary transition-colors"
              />
              <p className="text-xs text-muted-foreground">
                Tùy chọn: Bảo vệ mật khẩu bổ sung ở cấp độ steganography
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="mode" className="text-foreground font-medium">Chế độ mã hóa</Label>
              <Select onValueChange={(value) => {
                setMode(value);
                if (algorithms) {
                  setSelectedAlgorithm(algorithms.algorithms[value as keyof typeof algorithms.algorithms]);
                }
                if (errors.mode) setErrors(prev => ({ ...prev, mode: '' }));
              }}>
                <SelectTrigger className="bg-input border-border focus:border-primary">
                  <SelectValue placeholder="Chọn chế độ mã hóa" />
                </SelectTrigger>
                <SelectContent className="bg-popover border-border">
                  {algorithms && Object.entries(algorithms.algorithms).map(([key, algorithm]) => (
                    <SelectItem key={key} value={key}>{algorithm.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {errors.mode && (
                <div className="flex items-center gap-2 text-destructive text-sm">
                  <AlertCircle className="h-4 w-4" />
                  {errors.mode}
                </div>
              )}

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
            </div>

            <Button
              type="submit"
              disabled={isLoading}
              className="w-full bg-gradient-primary hover:opacity-90 text-primary-foreground font-semibold py-3 shadow-primary transition-all duration-300 hover:shadow-glow disabled:opacity-50"
            >
              {isLoading ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Đang xử lý...
                </>
              ) : (
                'Ẩn thông tin và mã hoá'
              )}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
};
import React, { useCallback, useState } from "react";
import { Upload, X, ImageIcon } from "lucide-react";
import { cn } from "@/lib/utils";

interface FileUploadProps {
  onFileSelect: (file: File) => void;
  accept?: string;
  maxSize?: number;
  className?: string;
  preview?: string;
  onClearPreview?: () => void;
}

export const FileUpload: React.FC<FileUploadProps> = ({
  onFileSelect,
  accept = "image/*",
  maxSize = 100 * 1024 * 1024, // 10MB
  className,
  preview,
  onClearPreview,
}) => {
  const [isDragOver, setIsDragOver] = useState(false);
  const [error, setError] = useState<string>("");

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragOver(false);
      setError("");

      const files = Array.from(e.dataTransfer.files);
      const file = files[0];

      if (!file) return;

      if (file.size > maxSize) {
        setError(`Kích thước file phải nhỏ hơn ${maxSize / (1024 * 1024)}MB`);
        return;
      }

      if (!file.type.match(accept.replace("*", ".*"))) {
        setError("Loại file không hợp lệ");
        return;
      }

      onFileSelect(file);
    },
    [onFileSelect, maxSize, accept],
  );

  const handleFileInput = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file) return;

      setError("");

      if (file.size > maxSize) {
        setError(`Kích thước file phải nhỏ hơn ${maxSize / (1024 * 1024)}MB`);
        return;
      }

      onFileSelect(file);
    },
    [onFileSelect, maxSize],
  );

  return (
    <div className={cn("space-y-2", className)}>
      <div
        className={cn(
          "relative border-2 border-dashed rounded-lg transition-all duration-300",
          "hover:border-primary/50 hover:bg-gradient-glow",
          isDragOver
            ? "border-primary bg-gradient-glow scale-105"
            : "border-border",
          preview ? "p-2" : "p-8",
          "group cursor-pointer",
        )}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <input
          type="file"
          accept={accept}
          onChange={handleFileInput}
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer z-10"
        />

        {preview ? (
          <div className="relative">
            <img
              src={preview}
              alt="Preview"
              className="w-full h-auto max-h-[500px] object-contain rounded-md"
            />
            {onClearPreview && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onClearPreview();
                }}
                className="absolute top-2 right-2 p-1.5 bg-destructive text-destructive-foreground rounded-full hover:bg-destructive/80 transition-colors"
              >
                <X className="h-4 w-4" />
              </button>
            )}
            <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity rounded-md flex items-center justify-center">
              <p className="text-white font-medium">
                Nhấp hoặc kéo thả để thay thế
              </p>
            </div>
          </div>
        ) : (
          <div className="text-center">
            <div className="mx-auto h-16 w-16 mb-4 bg-gradient-primary rounded-full flex items-center justify-center shadow-glow">
              <Upload className="h-8 w-8 text-primary-foreground" />
            </div>
            <h3 className="text-lg font-semibold mb-2">Tải lên hình ảnh</h3>
            <p className="text-muted-foreground mb-4">
              Kéo thả hình ảnh vào đây, hoặc nhấp để duyệt
            </p>
            <div className="flex items-center justify-center gap-2 text-sm text-muted-foreground">
              <ImageIcon className="h-4 w-4" />
              <span>
                Hỗ trợ: JPG, PNG, GIF (Tối đa {maxSize / (1024 * 1024)}MB)
              </span>
            </div>
          </div>
        )}
      </div>

      {error && <p className="text-destructive text-sm font-medium">{error}</p>}
    </div>
  );
};


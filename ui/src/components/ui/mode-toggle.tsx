import React from "react";
import { Eye, EyeOff, Info } from "lucide-react";
import { cn } from "@/lib/utils";

interface ModeToggleProps {
  mode: "encode" | "decode" | "info";
  onModeChange: (mode: "encode" | "decode" | "info") => void;
  className?: string;
}

export const ModeToggle: React.FC<ModeToggleProps> = ({
  mode,
  onModeChange,
  className,
}) => {
  return (
    <div
      className={cn(
        "inline-flex items-center bg-card border border-border rounded-lg p-1 shadow-card",
        className,
      )}
    >
      {/* Encode button */}
      <button
        onClick={() => onModeChange("encode")}
        className={cn(
          "flex items-center gap-2 px-6 py-3 rounded-md font-medium transition-all duration-300",
          mode === "encode"
            ? "bg-gradient-primary text-primary-foreground shadow-primary"
            : "text-muted-foreground hover:text-foreground hover:bg-muted/50",
        )}
      >
        <EyeOff className="h-4 w-4" />
        Mã hóa
      </button>

      {/* Decode button */}
      <button
        onClick={() => onModeChange("decode")}
        className={cn(
          "flex items-center gap-2 px-6 py-3 rounded-md font-medium transition-all duration-300",
          mode === "decode"
            ? "bg-gradient-primary text-primary-foreground shadow-primary"
            : "text-muted-foreground hover:text-foreground hover:bg-muted/50",
        )}
      >
        <Eye className="h-4 w-4" />
        Giải mã
      </button>

      {/* Show Info button */}
      <button
        onClick={() => onModeChange("info")}
        className={cn(
          "flex items-center gap-2 px-6 py-3 rounded-md font-medium transition-all duration-300",
          mode === "info"
            ? "bg-gradient-primary text-primary-foreground shadow-primary"
            : "text-muted-foreground hover:text-foreground hover:bg-muted/50",
        )}
      >
        <Info className="h-4 w-4" />
        Phân tích ảnh
      </button>
    </div>
  );
};


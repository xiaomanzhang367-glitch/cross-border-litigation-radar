import { forwardRef, type InputHTMLAttributes } from "react";
import { cn } from "../../lib/cn";

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(
  function Input({ className, ...rest }, ref) {
    return (
      <input
        ref={ref}
        className={cn(
          "h-10 px-3 rounded-md border border-ink-200 bg-white text-sm text-ink-900",
          "placeholder:text-ink-400",
          "focus:border-ink-500 focus:outline-none focus:ring-2 focus:ring-ink-500/20",
          "transition",
          className
        )}
        {...rest}
      />
    );
  }
);

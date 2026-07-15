import { useState, type ReactNode } from "react";

interface Props {
  text: string;
  children: ReactNode;
  side?: "top" | "bottom";
}

export function Tooltip({ text, children, side = "top" }: Props) {
  const [show, setShow] = useState(false);
  const pos = side === "top" ? "bottom-full mb-2" : "top-full mt-2";
  return (
    <span
      className="relative inline-flex"
      onMouseEnter={() => setShow(true)}
      onMouseLeave={() => setShow(false)}
    >
      {children}
      {show && (
        <span
          className={`absolute ${pos} left-1/2 -translate-x-1/2 z-50 whitespace-pre-line text-[11px] leading-snug bg-ink-900 text-ink-50 rounded-md px-2.5 py-1.5 w-64 shadow-xl border border-ink-800`}
          role="tooltip"
        >
          {text}
        </span>
      )}
    </span>
  );
}

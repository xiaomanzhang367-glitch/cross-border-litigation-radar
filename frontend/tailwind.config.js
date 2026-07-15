/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        // 正文中英夹杂：无衬线为主
        sans: [
          '"Inter"',
          "system-ui",
          "-apple-system",
          '"Segoe UI"',
          '"PingFang SC"',
          '"Microsoft YaHei"',
          "sans-serif",
        ],
        // 标题：中文 Serif（思源宋体）+ 英文 Serif（Cormorant）—— 法律感
        serif: [
          '"Cormorant Garamond"',
          '"Source Han Serif SC"',
          '"Noto Serif SC"',
          '"Songti SC"',
          '"SimSun"',
          "serif",
        ],
        mono: ['"JetBrains Mono"', "ui-monospace", "Consolas", "monospace"],
      },
      colors: {
        // 深靛蓝（权威 · 法律色）
        ink: {
          50:  "#f5f7fb",
          100: "#e7ecf5",
          200: "#c9d3e6",
          300: "#a3b3d1",
          400: "#7089b6",
          500: "#4a648e",
          600: "#334c74",
          700: "#243a5c",
          800: "#182848",
          900: "#0f1c34",
          950: "#080f1f",
        },
        // 温金（价值 · 荣誉）
        gold: {
          50:  "#fbf7ec",
          100: "#f4e8c6",
          200: "#ead089",
          300: "#dfb54c",
          400: "#c99a29",
          500: "#b18219",
          600: "#8f6712",
          700: "#6d4f10",
          800: "#4b370c",
          900: "#2e2208",
        },
        // 品牌主色沿用 brand （兼容既有代码）
        brand: {
          50:  "#f5f7fb",
          100: "#e7ecf5",
          200: "#c9d3e6",
          300: "#a3b3d1",
          400: "#7089b6",
          500: "#4a648e",
          600: "#334c74",
          700: "#243a5c",
          800: "#182848",
          900: "#0f1c34",
        },
        // 语义色：警戒(红)/警告(琥珀)/绿/信息(靛)
        danger: {
          DEFAULT: "#b91c1c",
          soft: "#fee2e2",
        },
        warn: {
          DEFAULT: "#b45309",
          soft: "#fef3c7",
        },
        ok: {
          DEFAULT: "#047857",
          soft: "#d1fae5",
        },
        // 纸质背景（比纯白柔和）
        paper: "#f7f5f0",
      },
      boxShadow: {
        card: "0 1px 2px rgba(15, 28, 52, 0.04), 0 4px 12px rgba(15, 28, 52, 0.06)",
        "card-hover": "0 4px 8px rgba(15, 28, 52, 0.06), 0 12px 32px rgba(15, 28, 52, 0.08)",
        inset: "inset 0 1px 0 rgba(255,255,255,0.04)",
      },
      borderRadius: {
        xl2: "1.25rem",
      },
      backgroundImage: {
        "hero-linen":
          "radial-gradient(1200px 600px at 50% -20%, rgba(74,100,142,0.35), transparent 70%), linear-gradient(180deg, #0f1c34 0%, #182848 50%, #0f1c34 100%)",
      },
    },
  },
  plugins: [],
};

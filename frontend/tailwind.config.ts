import type { Config } from "tailwindcss";
import tailwindcssAnimate from "tailwindcss-animate";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "hsl(var(--paper) / <alpha-value>)",
        ink: {
          100: "hsl(var(--ink-100) / <alpha-value>)",
          200: "hsl(var(--ink-200) / <alpha-value>)",
          300: "hsl(var(--ink-300) / <alpha-value>)",
          400: "hsl(var(--ink-400) / <alpha-value>)",
          500: "hsl(var(--ink-500) / <alpha-value>)",
          700: "hsl(var(--ink-700) / <alpha-value>)",
          900: "hsl(var(--ink-900) / <alpha-value>)",
        },
        cta: {
          300: "hsl(var(--cta-300) / <alpha-value>)",
          400: "hsl(var(--cta-400) / <alpha-value>)",
          500: "hsl(var(--cta-500) / <alpha-value>)",
          600: "hsl(var(--cta-600) / <alpha-value>)",
          700: "hsl(var(--cta-700) / <alpha-value>)",
        },
        risk: {
          red: "hsl(var(--risk-red) / <alpha-value>)",
          amber: "hsl(var(--risk-amber) / <alpha-value>)",
          green: "hsl(var(--risk-green) / <alpha-value>)",
        },
        riskBg: {
          red: "hsl(var(--risk-bg-red) / <alpha-value>)",
          amber: "hsl(var(--risk-bg-amber) / <alpha-value>)",
          green: "hsl(var(--risk-bg-green) / <alpha-value>)",
        },
        background: "hsl(var(--background) / <alpha-value>)",
        foreground: "hsl(var(--foreground) / <alpha-value>)",
        card: {
          DEFAULT: "hsl(var(--card) / <alpha-value>)",
          foreground: "hsl(var(--card-foreground) / <alpha-value>)",
        },
        popover: {
          DEFAULT: "hsl(var(--popover) / <alpha-value>)",
          foreground: "hsl(var(--popover-foreground) / <alpha-value>)",
        },
        primary: {
          DEFAULT: "hsl(var(--primary) / <alpha-value>)",
          foreground: "hsl(var(--primary-foreground) / <alpha-value>)",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary) / <alpha-value>)",
          foreground: "hsl(var(--secondary-foreground) / <alpha-value>)",
        },
        muted: {
          DEFAULT: "hsl(var(--muted) / <alpha-value>)",
          foreground: "hsl(var(--muted-foreground) / <alpha-value>)",
        },
        accent: {
          DEFAULT: "hsl(var(--accent) / <alpha-value>)",
          foreground: "hsl(var(--accent-foreground) / <alpha-value>)",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive) / <alpha-value>)",
          foreground: "hsl(var(--destructive-foreground) / <alpha-value>)",
        },
        border: "hsl(var(--border) / <alpha-value>)",
        input: "hsl(var(--input) / <alpha-value>)",
        ring: "hsl(var(--ring) / <alpha-value>)",
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
      fontFamily: {
        sans: [
          "Pretendard",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Noto Sans KR",
          "sans-serif",
        ],
        pretendard: [
          "Pretendard",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Noto Sans KR",
          "sans-serif",
        ],
        serif: [
          "Noto Serif KR",
          "Apple SD Gothic Neo",
          "Nanum Myeongjo",
          "ui-serif",
          "Georgia",
          "serif",
        ],
        mono: [
          "IBM Plex Mono",
          "ui-monospace",
          "SFMono-Regular",
          "monospace",
        ],
      },
      keyframes: {
        "accordion-down": {
          from: { height: "0" },
          to: { height: "var(--radix-accordion-content-height)" },
        },
        "accordion-up": {
          from: { height: "var(--radix-accordion-content-height)" },
          to: { height: "0" },
        },
      },
      animation: {
        "accordion-down": "accordion-down 0.2s ease-out",
        "accordion-up": "accordion-up 0.2s ease-out",
      },
    },
  },
  plugins: [tailwindcssAnimate],
};

export default config;

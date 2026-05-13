import { useEffect, useRef, useState } from "react";
import type { CSSProperties, RefObject } from "react";

export type RevealVariant = "up" | "scale";

export interface UseRevealOptions {
  delay?: number;
  variant?: RevealVariant;
  threshold?: number | number[];
  rootMargin?: string;
}

export interface UseRevealReturn<T extends HTMLElement> {
  ref: RefObject<T>;
  className: string;
  style: CSSProperties;
  "data-reveal": RevealVariant;
}

const DEFAULT_THRESHOLD = 0.15;
const DEFAULT_ROOT_MARGIN = "0px 0px -50px 0px";

export function useReveal<T extends HTMLElement = HTMLDivElement>(
  opts: UseRevealOptions = {},
): UseRevealReturn<T> {
  const {
    delay = 0,
    variant = "up",
    threshold = DEFAULT_THRESHOLD,
    rootMargin = DEFAULT_ROOT_MARGIN,
  } = opts;

  const ref = useRef<T>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    let mounted = true;

    if (
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
    ) {
      setVisible(true);
      return;
    }

    if (typeof IntersectionObserver === "undefined") {
      setVisible(true);
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        if (!mounted) return;
        const entry = entries[0];
        if (!entry?.isIntersecting) return;
        setVisible(true);
        observer.disconnect();
      },
      { threshold, rootMargin },
    );

    if (ref.current) observer.observe(ref.current);

    return () => {
      mounted = false;
      observer.disconnect();
    };
  }, [threshold, rootMargin]);

  const style = { "--reveal-delay": `${delay}ms` } as CSSProperties;

  return {
    ref,
    className: visible ? "reveal is-visible" : "reveal",
    style,
    "data-reveal": variant,
  };
}

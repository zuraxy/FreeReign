"use client";

import { useState } from "react";
import { Music } from "lucide-react";
import styles from "@/components/review/arena.module.css";

/** A song's own cover, or a plain tile when its file has none. */
export function Cover({ src, className }: { src: string; className?: string }) {
  const [missing, setMissing] = useState(false);
  return (
    <span className={`${styles.cover} ${className ?? ""}`} aria-hidden="true">
      {missing ? (
        <Music />
      ) : (
        // Covers come from the local engine, so there is nothing for next/image to optimize
        // eslint-disable-next-line @next/next/no-img-element
        <img src={src} alt="" onError={() => setMissing(true)} />
      )}
    </span>
  );
}

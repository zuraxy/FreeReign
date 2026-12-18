"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { Bell, Flame, User } from "lucide-react";
import styles from "@/components/review/arena.module.css";

export const DAILY_GOAL = 10;
export type Page = "arena" | "library" | "results";

interface ArenaHeaderProps {
  page: Page;
  listener: string;
  today: number | null;
  duelsLeft: number | null;
  comparisonsLeft: number;
  onPage: (page: Page) => void;
  onChangeListener: () => void;
}

/** A button with a small panel under it. Closes on Escape, outside, and after a choice. */
function Menu({
  label,
  icon,
  children,
}: {
  label: string;
  icon: ReactNode;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const outside = (event: MouseEvent) => {
      if (!box.current?.contains(event.target as Node)) setOpen(false);
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("mousedown", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);
  return (
    <div className={styles.menu} ref={box}>
      <button
        type="button"
        className={styles.round}
        aria-label={label}
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        {icon}
      </button>
      {open && (
        <div className={styles.menuPanel} onClick={() => setOpen(false)}>
          {children}
        </div>
      )}
    </div>
  );
}

export function ArenaHeader({
  page,
  listener,
  today,
  duelsLeft,
  comparisonsLeft,
  onPage,
  onChangeListener,
}: ArenaHeaderProps) {
  const tab = (name: Page, label: string) => (
    <button
      type="button"
      aria-current={page === name ? "page" : undefined}
      onClick={() => onPage(name)}
    >
      {label}
    </button>
  );
  return (
    <header className={styles.header}>
      <div className={styles.brand}>
        <span className={styles.mark} aria-hidden="true" />
        Route DJ
      </div>
      <nav aria-label="Main">
        {/* A full page load, so the other player stops and lets go of its audio */}
        {/* eslint-disable-next-line @next/next/no-html-link-for-pages */}
        <a href="/">Explore</a>
        {tab("arena", "Arena")}
        {tab("library", "Library")}
      </nav>
      <div className={styles.headerSide}>
        {today !== null && (
          <p
            className={styles.daily}
            title={`${today} duels answered today. The goal is ${DAILY_GOAL}.`}
          >
            <Flame size={20} aria-hidden="true" />
            <span>Daily Challenge</span>
            <b>
              {Math.min(today, DAILY_GOAL)}/{DAILY_GOAL}
            </b>
          </p>
        )}
        {listener && (
          <Menu label="What is waiting" icon={<Bell size={22} />}>
            {duelsLeft !== null && (
              <button type="button" onClick={() => onPage("arena")}>
                {duelsLeft
                  ? `${duelsLeft} ${duelsLeft === 1 ? "duel" : "duels"} to answer`
                  : "Every duel is answered"}
              </button>
            )}
            <button type="button" onClick={() => onPage("library")}>
              {comparisonsLeft
                ? `${comparisonsLeft} three-way ${comparisonsLeft === 1 ? "comparison" : "comparisons"} to finish`
                : "Every three-way comparison is finished"}
            </button>
          </Menu>
        )}
        <Menu label="You" icon={<User size={22} />}>
          {listener && <p>Listening as {listener}</p>}
          {listener && (
            <button type="button" onClick={onChangeListener}>
              Change listener
            </button>
          )}
          <button type="button" onClick={() => onPage("results")}>
            Results and export
          </button>
        </Menu>
      </div>
    </header>
  );
}

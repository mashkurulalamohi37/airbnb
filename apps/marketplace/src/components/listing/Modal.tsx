"use client";
import { useEffect } from "react";
import { Icon } from "../Icons";

export function Modal({ title, onClose, children, wide = false }: { title: string; onClose: () => void; children: React.ReactNode; wide?: boolean }) {
  useEffect(() => {
    const esc = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", esc);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { window.removeEventListener("keydown", esc); document.body.style.overflow = prev; };
  }, [onClose]);
  return (
    <div role="dialog" aria-modal="true" aria-label={title} onClick={onClose}
      className="fixed inset-0 z-[60] flex items-end justify-center bg-[#0b1418]/55 backdrop-blur-sm sm:items-center sm:p-6">
      <div onClick={(e) => e.stopPropagation()}
        className={`fade-up flex max-h-[92vh] w-full flex-col overflow-hidden rounded-t-[1.6rem] bg-white shadow-2xl sm:rounded-[1.6rem] ${wide ? "sm:max-w-5xl" : "sm:max-w-2xl"}`}>
        <div className="flex items-center justify-between gap-4 border-b border-line px-6 py-4">
          <h2 className="text-xl">{title}</h2>
          <button onClick={onClose} aria-label="Close" className="grid h-9 w-9 place-items-center rounded-full hover:bg-sand"><Icon name="close" size={18} strokeWidth={2} /></button>
        </div>
        <div className="overflow-y-auto px-6 py-6">{children}</div>
      </div>
    </div>
  );
}

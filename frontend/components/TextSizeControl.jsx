"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui";

const levels = [100, 112.5, 125];
const storageKey = "inpatient-text-size";
const validLevel = value => levels.includes(Number(value)) ? Number(value) : 100;

function applyTextSize(value) {
  const next = validLevel(value);
  document.documentElement.dataset.textSize = String(next);
  return next;
}

function readStoredTextSize() {
  try { return validLevel(localStorage.getItem(storageKey)); }
  catch { return 100; }
}

export function TextSizeSync() {
  useEffect(() => {
    applyTextSize(readStoredTextSize());
    const sync = event => {
      if (event.key === storageKey || event.key === null) applyTextSize(event.newValue);
    };
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);
  return null;
}

export function TextSizeControl({ variant = "bar" } = {}) {
  const [level, setLevel] = useState(100);

  function apply(value) {
    setLevel(applyTextSize(value));
  }

  useEffect(() => {
    apply(readStoredTextSize());
    const sync = event => {
      if (event.key === storageKey || event.key === null) apply(event.newValue);
    };
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);

  function change(next) {
    apply(next);
    try { localStorage.setItem(storageKey, String(next)); }
    catch { /* Text sizing still works when device storage is unavailable. */ }
  }

  const index = levels.indexOf(level);
  const className = variant === "header" ? "text-size-control text-size-control--header" : "text-size-control";
  return <section className={className} aria-label="ปรับขนาดตัวอักษร">
    <span className="text-size-caption">ตัวอักษร <span role="status" aria-live="polite" aria-atomic="true"><span className="ui-sr-only">ขนาดปัจจุบัน </span><strong>{level}%</strong></span></span>
    <div className="text-size-buttons" role="group" aria-label="เลือกระดับขนาดตัวอักษร">
      <Button variant="secondary" aria-label="ลดขนาดตัวอักษร" title="ลดขนาดตัวอักษร" disabled={index === 0} onClick={() => change(levels[index - 1])}>ก−</Button>
      <Button variant="ghost" aria-label="ขนาดปกติ" aria-pressed={level === 100} onClick={() => change(100)}><span className="text-size-reset-full">ขนาดปกติ</span><span className="text-size-reset-short" aria-hidden="true">ปกติ</span></Button>
      <Button variant="secondary" aria-label="เพิ่มขนาดตัวอักษร" title="เพิ่มขนาดตัวอักษร" disabled={index === levels.length - 1} onClick={() => change(levels[index + 1])}>ก+</Button>
    </div>
  </section>;
}

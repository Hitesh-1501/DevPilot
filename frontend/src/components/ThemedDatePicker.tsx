import { CalendarDays, ChevronLeft, ChevronRight } from "lucide-react";
import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent } from "react";

interface ThemedDatePickerProps {
  value: string;
  onChange: (value: string) => void;
  ariaLabel: string;
  invalid?: boolean;
}

const parseDate = (value: string) => {
  const [year, month, day] = value.split("-").map(Number);
  return year && month && day ? new Date(year, month - 1, day) : null;
};

const toValue = (date: Date) => {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
};

const sameDay = (left: Date, right: Date) => toValue(left) === toValue(right);
const monthLabel = (date: Date) => date.toLocaleDateString(undefined, { month: "long", year: "numeric" });

export function ThemedDatePicker({ value, onChange, ariaLabel, invalid = false }: ThemedDatePickerProps) {
  const dialogId = useId();
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const selected = parseDate(value);
  const [open, setOpen] = useState(false);
  const [viewMonth, setViewMonth] = useState(() => selected ?? new Date());

  useEffect(() => {
    const nextSelected = parseDate(value);
    if (nextSelected) setViewMonth(nextSelected);
  }, [value]);

  useEffect(() => {
    if (!open) return;
    const close = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, [open]);

  const days = useMemo(() => {
    const first = new Date(viewMonth.getFullYear(), viewMonth.getMonth(), 1);
    const start = new Date(first);
    start.setDate(first.getDate() - first.getDay());
    return Array.from({ length: 42 }, (_, index) => {
      const date = new Date(start);
      date.setDate(start.getDate() + index);
      return date;
    });
  }, [viewMonth]);

  const changeMonth = (offset: number) => setViewMonth((current) => new Date(current.getFullYear(), current.getMonth() + offset, 1));
  const choose = (date: Date) => {
    onChange(toValue(date));
    setOpen(false);
    window.requestAnimationFrame(() => triggerRef.current?.focus());
  };
  const closeWithKeyboard = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "Escape") {
      event.preventDefault();
      setOpen(false);
      triggerRef.current?.focus();
    }
  };

  return <div className={`themed-date ${open ? "is-open" : ""}`} ref={rootRef}>
    <button
      ref={triggerRef}
      type="button"
      className="themed-date__trigger"
      aria-label={ariaLabel}
      aria-haspopup="dialog"
      aria-expanded={open}
      aria-controls={dialogId}
      aria-invalid={invalid || undefined}
      onClick={() => setOpen((current) => !current)}
    >
      <span className={value ? "" : "is-placeholder"}>{value || "mm/dd/yyyy"}</span><CalendarDays size={15} aria-hidden="true" />
    </button>
    {open && <div id={dialogId} className="themed-date__popover" role="dialog" aria-modal="false" aria-label={`${ariaLabel} calendar`} onKeyDown={closeWithKeyboard}>
      <header><strong>{monthLabel(viewMonth)}</strong><div><button type="button" aria-label="Previous month" onClick={() => changeMonth(-1)}><ChevronLeft size={16} /></button><button type="button" aria-label="Next month" onClick={() => changeMonth(1)}><ChevronRight size={16} /></button></div></header>
      <div className="themed-date__week" aria-hidden="true">{["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"].map((day) => <span key={day}>{day}</span>)}</div>
      <div className="themed-date__grid" role="grid" aria-label={monthLabel(viewMonth)}>{days.map((date) => {
        const isSelected = Boolean(selected && sameDay(date, selected));
        const isToday = sameDay(date, new Date());
        return <button
          type="button"
          role="gridcell"
          key={toValue(date)}
          className={`${date.getMonth() !== viewMonth.getMonth() ? "is-outside" : ""} ${isSelected ? "is-selected" : ""} ${isToday ? "is-today" : ""}`.trim()}
          aria-label={date.toLocaleDateString(undefined, { dateStyle: "long" })}
          aria-selected={isSelected}
          onClick={() => choose(date)}
        >{date.getDate()}</button>;
      })}</div>
      <footer><button type="button" onClick={() => { onChange(""); setOpen(false); triggerRef.current?.focus(); }}>Clear</button><button type="button" onClick={() => choose(new Date())}>Today</button></footer>
    </div>}
  </div>;
}

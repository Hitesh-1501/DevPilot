export function rovingIndexForKey(current: number, key: string, count: number): number | null {
  if (count < 1) return null;
  if (key === "Home") return 0;
  if (key === "End") return count - 1;
  if (key === "ArrowRight" || key === "ArrowDown") return (current + 1) % count;
  if (key === "ArrowLeft" || key === "ArrowUp") return (current - 1 + count) % count;
  return null;
}

export function focusableElements(container: HTMLElement): HTMLElement[] {
  return Array.from(container.querySelectorAll<HTMLElement>('a[href], button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])'))
    .filter((element) => !element.hasAttribute("hidden") && element.getAttribute("aria-hidden") !== "true");
}

export function wrappedTabIndex(activeIndex: number, count: number, shiftKey: boolean): number | null {
  if (count < 1) return null;
  if (shiftKey && activeIndex <= 0) return count - 1;
  if (!shiftKey && activeIndex >= count - 1) return 0;
  return null;
}

export function trapTabKey(event: KeyboardEvent, container: HTMLElement): boolean {
  if (event.key !== "Tab") return false;
  const elements = focusableElements(container);
  if (!elements.length) return false;
  const activeIndex = elements.indexOf(document.activeElement as HTMLElement);
  const next = wrappedTabIndex(activeIndex, elements.length, event.shiftKey);
  if (next !== null) { event.preventDefault(); elements[next].focus(); return true; }
  return false;
}

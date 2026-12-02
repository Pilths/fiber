import { useEffect, useRef } from "react";

// A short message after an action. A manual popover sits in the top layer, so it shows above an open drawer.
export function Toast({ text, onGone }: { text: string; onGone: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const box = ref.current;
    box?.showPopover();
    const timer = setTimeout(onGone, 3000);
    return () => {
      clearTimeout(timer);
      box?.hidePopover();
    };
  }, [text, onGone]);
  return (
    <div ref={ref} popover="manual" role="status"
      className="fixed inset-auto bottom-6 left-1/2 m-0 -translate-x-1/2 rounded-md bg-foreground px-4 py-2 text-body font-semibold text-white">
      {text}
    </div>
  );
}

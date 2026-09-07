import { useEffect, useId } from "react";
import type { MouseEvent, PropsWithChildren } from "react";

type ModalProps = PropsWithChildren<{
  title: string;
  open: boolean;
  onClose: () => void;
}>;

export function Modal({ title, open, onClose, children }: ModalProps) {
  const titleId = useId();

  useEffect(() => {
    if (!open) return;

    // 마우스 없이도 닫을 수 있도록 열린 동안에만 Escape 키 구독
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onClose, open]);

  if (!open) return null;

  function handleBackdropClick(event: MouseEvent<HTMLDivElement>) {
    // 모달 내용 클릭은 유지하고 바깥 배경을 직접 클릭한 경우에만 닫는다.
    if (event.target === event.currentTarget) onClose();
  }

  return (
    <div
      className="fixed inset-0 z-50 grid place-items-center bg-zinc-950/45 p-4 sm:p-6"
      onMouseDown={handleBackdropClick}
    >
      <section
        aria-labelledby={titleId}
        aria-modal="true"
        className="max-h-[85vh] w-full max-w-2xl overflow-hidden rounded-lg bg-white shadow-xl"
        role="dialog"
      >
        <header className="flex items-center justify-between gap-4 border-b border-zinc-200 px-5 py-4 sm:px-6">
          <h2 className="text-lg font-semibold text-zinc-950" id={titleId}>{title}</h2>
          <button
            className="text-sm font-medium text-zinc-500 hover:text-zinc-950"
            onClick={onClose}
            type="button"
          >
            닫기
          </button>
        </header>
        <div className="max-h-[calc(85vh-65px)] overflow-y-auto p-5 sm:p-6">{children}</div>
      </section>
    </div>
  );
}

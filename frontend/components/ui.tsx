import { X } from "lucide-react";
import { useEffect, useRef } from "react";
import type { ReactNode } from "react";
import { Button } from "./ui/button";
export { Button };

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => { dialog.current?.showModal(); }, []);
  return <dialog className="dialog" ref={dialog} onCancel={onClose} aria-label={title}
    onClick={(event) => { if (event.target === event.currentTarget) onClose(); }}>
    <div className="dialog-inner">
      <div className="dialog-head"><h2>{title}</h2><Button className="icon" onClick={onClose} aria-label="Close"><X size={19} /></Button></div>
      {children}
    </div>
  </dialog>;
}

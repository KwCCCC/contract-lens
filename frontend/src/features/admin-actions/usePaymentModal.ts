import { useState } from "react";

export function usePaymentModal() {
  const [open, setOpen] = useState(false);
  return {
    open,
    openPaymentModal: () => setOpen(true),
    closePaymentModal: () => setOpen(false),
  };
}

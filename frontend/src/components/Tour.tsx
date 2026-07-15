import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ArrowRight, X } from "lucide-react";

/** Ultra-light 3-step tour. Persists dismissal in localStorage.
 * No package dependency — one file, ~60 lines. */

const STEPS = [
  {
    title: "案件看板",
    body: "这里是雷达实时抓取到的案件。红色 CRITICAL 优先看，是最可能有中国被告 + 最紧迫的。",
  },
  {
    title: "关注列表",
    body: "点侧栏「关注列表」加你要监控的公司/关键词。下一次抓取匹配到就会自动预警。",
  },
  {
    title: "抗辩清单",
    body: "任意案件点进去 → 生成清单 → 得到中英文 Hague 送达瑕疵检查表，可下载 .md。",
  },
];

const KEY = "radar_tour_dismissed";

export default function Tour({ storageKey = KEY }: { storageKey?: string }) {
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState(0);

  useEffect(() => {
    if (typeof window === "undefined") return;
    if (!localStorage.getItem(storageKey)) {
      const t = setTimeout(() => setOpen(true), 600);
      return () => clearTimeout(t);
    }
  }, [storageKey]);

  function close() {
    localStorage.setItem(storageKey, String(Date.now()));
    setOpen(false);
  }

  function next() {
    if (step < STEPS.length - 1) setStep(step + 1);
    else close();
  }

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center px-6"
          onClick={close}
        >
          <motion.div
            initial={{ y: 20, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 20, opacity: 0 }}
            onClick={(e) => e.stopPropagation()}
            className="max-w-md w-full bg-white rounded-2xl shadow-2xl border border-slate-200 p-6 relative"
          >
            <button
              onClick={close}
              className="absolute top-3 right-3 text-slate-400 hover:text-slate-600"
            >
              <X className="w-4 h-4" />
            </button>
            <div className="text-xs text-brand-600 uppercase tracking-widest mb-2">
              新手引导 · {step + 1} / {STEPS.length}
            </div>
            <h3 className="text-lg font-semibold text-slate-900 mb-2">{STEPS[step].title}</h3>
            <p className="text-sm text-slate-600 leading-relaxed mb-6">{STEPS[step].body}</p>
            <div className="flex items-center justify-between">
              <div className="flex gap-1">
                {STEPS.map((_, i) => (
                  <span
                    key={i}
                    className={`w-1.5 h-1.5 rounded-full ${
                      i === step ? "bg-brand-600" : "bg-slate-300"
                    }`}
                  />
                ))}
              </div>
              <div className="flex gap-2">
                <button onClick={close} className="text-xs text-slate-500 hover:text-slate-700">
                  跳过
                </button>
                <button
                  onClick={next}
                  className="inline-flex items-center gap-1 px-4 py-1.5 bg-brand-600 hover:bg-brand-700 text-white rounded-md text-sm"
                >
                  {step === STEPS.length - 1 ? "开始使用" : "下一步"}
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { AlertTriangle, Bell, ShieldAlert, Zap, Radar, Building2, ArrowRight, CheckCircle2 } from "lucide-react";
import { useEffect, useState } from "react";

/** Approximate lat/lng for the top US federal district courts, plotted onto an
 * inline SVG map projection. Not GIS-accurate; just enough to convey coverage. */
const COURT_PINS: { id: string; label: string; x: number; y: number }[] = [
  { id: "cacd", label: "C.D. Cal.", x: 90, y: 210 },
  { id: "nysd", label: "S.D.N.Y.", x: 640, y: 165 },
  { id: "ilnd", label: "N.D. Ill.", x: 470, y: 175 },
  { id: "txed", label: "E.D. Tex.", x: 400, y: 275 },
  { id: "vaed", label: "E.D. Va.", x: 605, y: 200 },
  { id: "nysc", label: "SCOTUS", x: 610, y: 195 },
  { id: "flsd", label: "S.D. Fla.", x: 585, y: 320 },
  { id: "wawd", label: "W.D. Wash.", x: 100, y: 100 },
  { id: "ganp", label: "N.D. Ga.", x: 525, y: 265 },
  { id: "mad",  label: "D. Mass.", x: 660, y: 145 },
];

const SAMPLE_TICKER = [
  { court: "S.D.N.Y.", case: "Nintendo v. Schedule A (SHENZHEN 等 156 被告)", tier: "CRITICAL" },
  { court: "C.D. Cal.", case: "Sunpower v. Zhejiang Solar Energy Group Ltd.", tier: "HIGH" },
  { court: "N.D. Ill.", case: "Louis Vuitton v. Schedule A (Fujian/Shanghai 等)", tier: "CRITICAL" },
  { court: "C.D. Cal.", case: "SEC v. Wuxi BioTech USA Inc.", tier: "HIGH" },
  { court: "E.D. Tex.", case: "Acme Semiconductor v. Broadcom", tier: "MID" },
];

function tierClass(tier: string) {
  switch (tier) {
    case "CRITICAL": return "bg-red-500/90 text-white";
    case "HIGH": return "bg-orange-500/90 text-white";
    case "MID": return "bg-amber-500/90 text-white";
    default: return "bg-slate-400 text-white";
  }
}

export default function Landing() {
  const [tick, setTick] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setTick((t) => (t + 1) % SAMPLE_TICKER.length), 2200);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 text-slate-100">
      {/* NAV */}
      <nav className="max-w-7xl mx-auto px-6 py-5 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-6 h-6 text-brand-500" />
          <span className="font-semibold">跨境司法风险预警</span>
          <span className="text-xs text-slate-500 hidden sm:inline">Cross-Border Litigation Radar</span>
        </div>
        <div className="flex items-center gap-3">
          <Link to="/demo" className="text-sm text-slate-300 hover:text-white">先体验 Demo</Link>
          <Link
            to="/login"
            className="text-sm px-4 py-1.5 bg-brand-600 hover:bg-brand-700 text-white rounded-md"
          >
            登录 / 注册
          </Link>
        </div>
      </nav>

      {/* HERO */}
      <section className="max-w-7xl mx-auto px-6 pt-8 md:pt-16 pb-16 grid lg:grid-cols-2 gap-10 items-center">
        <div>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-500/10 border border-brand-500/30 text-brand-300 text-xs mb-4">
              <Radar className="w-3.5 h-3.5" /> 每 6 小时扫描 3,358 家美国法院
            </div>
            <h1 className="text-4xl md:text-5xl font-bold leading-tight">
              中国公司在美被起诉，<br />
              <span className="text-brand-400">最快 24 小时内</span>预警到你的邮箱
            </h1>
            <p className="mt-5 text-slate-300 text-lg leading-relaxed max-w-xl">
              基于 <a className="text-brand-300 underline" href="https://free.law/" target="_blank" rel="noreferrer">Free Law Project</a> 的
              CourtListener / RECAP 开源数据管道 + <a className="text-brand-300 underline" href="https://github.com/freelawproject/juriscraper" target="_blank" rel="noreferrer">Juriscraper</a>{" "}
              州法院爬虫，AI 识别中国被告主体，提前预警跨境诉讼风险，一键生成
              <span className="text-white font-medium"> Hague 送达瑕疵抗辩清单</span>。
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/demo"
                className="inline-flex items-center gap-2 px-5 py-3 bg-brand-600 hover:bg-brand-700 rounded-md font-medium"
              >
                立即体验 · 无需注册 <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                to="/register"
                className="inline-flex items-center gap-2 px-5 py-3 border border-slate-600 hover:border-slate-400 rounded-md"
              >
                创建监控账号
              </Link>
            </div>

            <div className="mt-8 flex items-center gap-6 text-xs text-slate-500">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-500" /> 100% 公开数据源
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-500" /> 开源可自建
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-500" /> 中英双语
              </span>
            </div>
          </motion.div>
        </div>

        {/* MAP HERO ART */}
        <div className="relative">
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.8 }}
            className="relative bg-slate-900/80 border border-slate-800 rounded-2xl p-6 shadow-2xl overflow-hidden"
          >
            <div className="text-xs text-slate-500 uppercase tracking-widest mb-2">
              Live Radar · 美国联邦法院立案实时流
            </div>
            <svg viewBox="0 0 750 400" className="w-full h-64">
              {/* stylized US outline (very abstract) */}
              <path
                d="M60 200 L120 130 L200 100 L340 90 L500 100 L620 130 L700 170 L710 240 L640 320 L520 350 L400 355 L260 340 L150 310 L70 260 Z"
                fill="rgba(30,41,59,0.6)"
                stroke="rgba(59,130,246,0.35)"
                strokeWidth="1.2"
              />
              {COURT_PINS.map((p, i) => (
                <g key={p.id}>
                  <motion.circle
                    cx={p.x}
                    cy={p.y}
                    r={6}
                    fill="#3b82f6"
                    initial={{ scale: 0 }}
                    animate={{ scale: [0, 1.6, 1] }}
                    transition={{ duration: 1.2, delay: i * 0.15 }}
                  />
                  <motion.circle
                    cx={p.x}
                    cy={p.y}
                    r={6}
                    fill="none"
                    stroke="#3b82f6"
                    strokeWidth="1.5"
                    initial={{ scale: 1, opacity: 0.7 }}
                    animate={{ scale: [1, 3.2], opacity: [0.7, 0] }}
                    transition={{ duration: 2.2, delay: i * 0.15, repeat: Infinity, repeatDelay: 1 }}
                  />
                </g>
              ))}
            </svg>

            {/* rolling ticker */}
            <div className="mt-4 border-t border-slate-800 pt-3 h-12 overflow-hidden">
              {SAMPLE_TICKER.map((t, i) => (
                <motion.div
                  key={i}
                  className="absolute text-xs w-[calc(100%-3rem)]"
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: tick === i ? 1 : 0, y: tick === i ? 0 : 20 }}
                  transition={{ duration: 0.5 }}
                >
                  <span className={`inline-block px-1.5 py-0.5 rounded text-[10px] font-medium ${tierClass(t.tier)}`}>
                    {t.tier}
                  </span>
                  <span className="text-slate-400 ml-2">{t.court}</span>
                  <span className="text-slate-200 ml-2">{t.case}</span>
                </motion.div>
              ))}
            </div>
          </motion.div>
        </div>
      </section>

      {/* PIPELINE ANIMATION */}
      <section className="bg-slate-900/50 border-y border-slate-800/60">
        <div className="max-w-7xl mx-auto px-6 py-16">
          <h2 className="text-2xl font-bold text-center mb-2">端到端 · 6 秒看懂</h2>
          <p className="text-center text-slate-400 text-sm mb-10">
            数据源 → AI 识别 → 风险评分 → 律所派单，一条流水线，永不停歇
          </p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[
              { title: "抓取", desc: "CourtListener v4 API + Juriscraper", ic: "🕷" },
              { title: "识别", desc: "拼音 + 地名 + LLM 判定 CN 被告", ic: "🔍" },
              { title: "评分", desc: "6 因子风险打分 + 答辩期倒计时", ic: "🎯" },
              { title: "派单", desc: "邮件 · 飞书 · 律所工作台", ic: "📮" },
            ].map((s, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.15 }}
                viewport={{ once: true }}
                className="relative bg-slate-900/80 border border-slate-800 rounded-xl p-5 text-center"
              >
                <div className="text-3xl mb-2">{s.ic}</div>
                <div className="font-semibold">{s.title}</div>
                <div className="text-xs text-slate-400 mt-1">{s.desc}</div>
                {i < 3 && (
                  <ArrowRight className="hidden md:block absolute -right-3 top-1/2 -translate-y-1/2 w-5 h-5 text-brand-500 bg-slate-950 rounded-full" />
                )}
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* 3 VALUE CARDS */}
      <section className="max-w-7xl mx-auto px-6 py-20">
        <div className="grid md:grid-cols-3 gap-6">
          <ValueCard
            icon={<Zap className="w-6 h-6 text-brand-400" />}
            title="24 小时内预警"
            body="CourtListener 立案 → 我们入库 → 邮件到你邮箱，中位 6 小时。当天答辩期倒计时可视化。"
            metric="≤ 6h"
          />
          <ValueCard
            icon={<AlertTriangle className="w-6 h-6 text-warn" />}
            title="精准识别中国被告"
            body="拼音音节 + 中国地名词典 + 中式后缀 + Schedule A 强关联 + LLM 二次判定。样本数据 P/R ≥ 0.9/0.75。"
            metric="P ≥ 90%"
          />
          <ValueCard
            icon={<Building2 className="w-6 h-6 text-emerald-400" />}
            title="Hague 抗辩清单"
            body="每个中国被告案自动生成 8 项抗辩要点：Art.10 保留、中央机关送达、Smart Study 判例。中英双语。"
            metric="8 项"
          />
        </div>
      </section>

      {/* FEATURED WORKFLOW */}
      <section className="bg-slate-900/40 border-t border-slate-800/60">
        <div className="max-w-5xl mx-auto px-6 py-20 grid md:grid-cols-2 gap-10 items-center">
          <div>
            <div className="text-xs text-brand-400 uppercase tracking-widest mb-2">Real user story</div>
            <h3 className="text-2xl font-bold mb-4">
              深夜收到 IP 冻结邮件？<br />
              <span className="text-brand-300">72 小时前我们就已经预警。</span>
            </h3>
            <ul className="space-y-3 text-slate-300 text-sm">
              <li className="flex gap-2"><Bell className="w-4 h-4 mt-0.5 text-brand-400 shrink-0" /> S.D.N.Y. 立案 → 我们抓取</li>
              <li className="flex gap-2"><Bell className="w-4 h-4 mt-0.5 text-brand-400 shrink-0" /> AI 识别到"SHENZHEN XYZ TECH CO LTD"匹配你关注列表</li>
              <li className="flex gap-2"><Bell className="w-4 h-4 mt-0.5 text-brand-400 shrink-0" /> 邮件发到企业法务；答辩期倒计时 21 天</li>
              <li className="flex gap-2"><Bell className="w-4 h-4 mt-0.5 text-brand-400 shrink-0" /> 一键调用合作律所应诉 + 生成抗辩清单</li>
            </ul>
          </div>
          <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 text-xs font-mono text-slate-300 space-y-2">
            <div><span className="text-slate-500">[2026-07-15 03:14]</span> 抓取 SDNY 新立案 1:26-cv-05001</div>
            <div><span className="text-slate-500">[2026-07-15 03:14]</span> 识别到 CN 被告 <span className="text-red-400">SHENZHEN HUAXING TECHNOLOGY CO., LTD.</span></div>
            <div><span className="text-slate-500">[2026-07-15 03:14]</span> 匹配关注列表 <span className="text-brand-300">"跨境电商监控"</span></div>
            <div><span className="text-slate-500">[2026-07-15 03:15]</span> 打分 <span className="text-red-400">CRITICAL 85.9</span></div>
            <div><span className="text-slate-500">[2026-07-15 03:15]</span> 发送预警邮件 → <span className="text-emerald-400">delivered</span></div>
            <div><span className="text-slate-500">[2026-07-15 03:15]</span> 生成 Hague 抗辩清单 (8 项)</div>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="max-w-5xl mx-auto px-6 py-20 text-center">
        <h2 className="text-3xl font-bold mb-4">3 分钟接入 · 24 小时看到第一条预警</h2>
        <p className="text-slate-400 mb-6">demo 账号：<code className="bg-slate-800 px-2 py-0.5 rounded">demo@example.com</code> / <code className="bg-slate-800 px-2 py-0.5 rounded">demo1234</code></p>
        <div className="flex flex-wrap justify-center gap-3">
          <Link to="/demo" className="px-6 py-3 bg-brand-600 hover:bg-brand-700 rounded-md font-medium">
            无门槛看 Demo →
          </Link>
          <Link to="/register" className="px-6 py-3 border border-slate-600 hover:border-slate-400 rounded-md">
            创建监控账号
          </Link>
        </div>
      </section>

      <footer className="border-t border-slate-800 py-8 text-center text-xs text-slate-500">
        Cross-Border Litigation Radar · MIT ·{" "}
        <a className="hover:text-slate-300" href="https://free.law/" target="_blank" rel="noreferrer">Powered by Free Law Project</a>
        {" · "}
        <a className="hover:text-slate-300" href="https://github.com/freelawproject/juriscraper" target="_blank" rel="noreferrer">Juriscraper</a>
      </footer>
    </div>
  );
}

function ValueCard({
  icon,
  title,
  body,
  metric,
}: {
  icon: React.ReactNode;
  title: string;
  body: string;
  metric: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 30 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-50px" }}
      className="relative bg-slate-900/60 border border-slate-800 rounded-2xl p-6 overflow-hidden group"
    >
      <div className="absolute -top-8 -right-8 w-32 h-32 bg-brand-500/10 rounded-full blur-2xl group-hover:bg-brand-500/20 transition" />
      <div className="relative">
        <div className="flex items-center justify-between mb-3">
          {icon}
          <span className="text-xs font-mono text-brand-300 bg-brand-500/10 px-2 py-0.5 rounded">
            {metric}
          </span>
        </div>
        <h3 className="text-lg font-semibold mb-2">{title}</h3>
        <p className="text-sm text-slate-400 leading-relaxed">{body}</p>
      </div>
    </motion.div>
  );
}

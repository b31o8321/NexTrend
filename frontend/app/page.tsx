import Link from "next/link";

export default function Home() {
  return (
    <main className="p-8 space-y-4">
      <h1 className="text-3xl font-bold">NexTrend 投研助手</h1>
      <ul className="space-y-2 underline">
        <li><Link href="/holdings">→ 持仓管理</Link></li>
        <li><Link href="/events">→ 事件流</Link></li>
        <li><Link href="/digests">→ 日报</Link></li>
      </ul>
    </main>
  );
}

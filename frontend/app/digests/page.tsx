"use client";
import { useQuery, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { eventsApi } from "@/lib/api";
import { DigestCard } from "@/components/digest-card";

const qc = new QueryClient();

function DigestsView() {
  const { data = [], isLoading } = useQuery({ queryKey: ["digests"], queryFn: eventsApi.listDigests });
  return (
    <div className="space-y-4 max-w-3xl mx-auto p-6">
      <h1 className="text-2xl font-semibold">投研日报</h1>
      {isLoading ? <p>加载中…</p> : data.length === 0 ? <p>暂无日报</p> :
        <div className="space-y-3">{data.map((d) => <DigestCard key={d.id} d={d} />)}</div>}
    </div>
  );
}

export default function Page() {
  return <QueryClientProvider client={qc}><DigestsView /></QueryClientProvider>;
}

"use client";
import { useQuery, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { eventsApi } from "@/lib/api";
import { EventCard } from "@/components/event-card";

const qc = new QueryClient();

function EventsView() {
  const { data = [], isLoading } = useQuery({
    queryKey: ["events"], queryFn: () => eventsApi.listEvents({ min_score: 5 }),
  });
  return (
    <div className="space-y-4 max-w-3xl mx-auto p-6">
      <h1 className="text-2xl font-semibold">事件流（macro ≥ 5）</h1>
      {isLoading ? <p>加载中…</p> : data.length === 0 ? <p>暂无事件</p> :
        <div className="space-y-3">{data.map((e) => <EventCard key={e.id} e={e} />)}</div>}
    </div>
  );
}

export default function Page() {
  return <QueryClientProvider client={qc}><EventsView /></QueryClientProvider>;
}

"use client";
import { use } from "react";
import { useQuery, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { eventsApi } from "@/lib/api";

const qc = new QueryClient();

function DigestDetail({ id }: { id: number }) {
  const { data, isLoading } = useQuery({ queryKey: ["digest", id], queryFn: () => eventsApi.getDigest(id) });
  if (isLoading) return <p className="p-6">加载中…</p>;
  if (!data) return <p className="p-6">未找到</p>;
  return (
    <article className="prose prose-sm max-w-3xl mx-auto p-6 whitespace-pre-wrap">
      {data.content_md}
    </article>
  );
}

export default function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  return <QueryClientProvider client={qc}><DigestDetail id={parseInt(id, 10)} /></QueryClientProvider>;
}

"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE!;

type AlertListItem = {
  id: number;
  code: string;
  title: string;
  incident_type: string;
  status: string;
  severity: string;
  tlp_effective: string;
  updated_at: string;
};

export default function Home() {
  const router = useRouter();
  const [alerts, setAlerts] = useState<AlertListItem[]>([]);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (!token) {
      router.push("/login");
      return;
    }

    (async () => {
      const res = await fetch(`${API_BASE}/api/alerts/`, {
        headers: { Authorization: `Bearer ${token}` },
      });

      if (res.status === 401) {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        router.push("/login");
        return;
      }

      if (!res.ok) {
        setErr(`Error ${res.status}`);
        return;
      }

      const data = await res.json();
      setAlerts(data);
    })().catch((e) => setErr(e.message));
  }, [router]);

  return (
    <main className="p-6">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">RDAS - Alertas</h1>

        <div className="flex gap-4">
          <button className="text-sm underline" onClick={() => router.push("/ingest")}>
            Ingest
          </button>

          <button
            className="text-sm underline"
            onClick={() => {
              localStorage.removeItem("access_token");
              localStorage.removeItem("refresh_token");
              router.push("/login");
            }}
          >
            Salir
          </button>
        </div>
      </div>

      {err && <div className="text-sm text-red-600 mb-3">{err}</div>}

      <div className="space-y-3">
        {alerts.map((a) => (
          <Link key={a.id} href={`/alerts/${a.id}`} className="block rounded-xl border p-4 hover:bg-gray-50">
            <div className="font-semibold">{a.code} — {a.title}</div>
            <div className="text-sm text-gray-600">
              {a.incident_type} · {a.severity} · {a.status} · TLP {a.tlp_effective}
            </div>
          </Link>
        ))}
      </div>
    </main>
  );
}

"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams, useRouter } from "next/navigation";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE!;

type Attachment = {
  id: number;
  filename: string;
  download_url: string | null;
  can_download: boolean;
  sha256: string;
  size_bytes: number;
  content_type: string;
  created_at: string;
};

export default function AlertDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);

  const token = useMemo(() => {
    if (typeof window === "undefined") return null;
    return localStorage.getItem("access_token");
  }, []);

  useEffect(() => {
    if (!token) {
      router.push("/login");
      return;
    }

    (async () => {
      const res = await fetch(`${API_BASE}/api/alerts/${id}/`, {
        headers: { Authorization: `Bearer ${token}` },
      });

      if (res.status === 401 || res.status === 403) {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        router.push("/login");
        return;
      }

      if (!res.ok) {
        setErr(`Error ${res.status}`);
        return;
      }

      setData(await res.json());
    })().catch((e) => setErr(e.message));
  }, [id, router, token]);

  async function downloadAttachment(att: Attachment) {
    if (!token) return;
    if (!att.download_url) {
      alert("No hay URL de descarga (probablemente no tienes permiso).");
      return;
    }

    const downloadUrl = att.download_url.startsWith("http")
      ? att.download_url
      : `${API_BASE}${att.download_url}`;

    const res = await fetch(downloadUrl, {
      headers: { Authorization: `Bearer ${token}` },
    });

    if (res.status === 403) {
      alert("No autorizado para descargar este adjunto.");
      return;
    }
    if (!res.ok) {
      alert(`Error descargando (${res.status})`);
      return;
    }

    const blob = await res.blob();
    const blobUrl = window.URL.createObjectURL(blob);

    const a = document.createElement("a");
    a.href = blobUrl;
    a.download = att.filename || "attachment";
    document.body.appendChild(a);
    a.click();
    a.remove();

    window.URL.revokeObjectURL(blobUrl);
  }

  // extrae adjuntos desde diffusions[].attachments
  const attachments: Attachment[] = useMemo(() => {
    if (!data?.diffusions) return [];
    const out: Attachment[] = [];
    for (const d of data.diffusions) {
      for (const a of d.attachments || []) out.push(a);
    }
    return out;
  }, [data]);

  return (
    <main className="p-6">
      <button className="text-sm underline mb-4" onClick={() => router.push("/")}>
        ← Volver
      </button>

      {err && <div className="text-sm text-red-600 mb-3">{err}</div>}
      {!data && !err && <div>Cargando...</div>}

      {data && (
        <>
          <h1 className="text-2xl font-semibold mb-2">
            {data.code} — {data.title}
          </h1>
          <div className="text-sm text-gray-600 mb-4">
            {data.incident_type} · {data.severity} · {data.status} · TLP {data.tlp_effective}
          </div>

          {/* Adjuntos */}
          <section className="rounded-xl border p-4 mb-4">
            <h2 className="text-lg font-semibold mb-2">Adjuntos</h2>

            {attachments.length === 0 && (
              <div className="text-sm text-gray-600">No hay adjuntos.</div>
            )}

            {attachments.length > 0 && (
              <ul className="space-y-2">
                {attachments.map((att) => (
                  <li key={att.id} className="flex items-center justify-between gap-3">
                    <div className="text-sm">
                      <div className="font-medium">{att.filename || `Attachment ${att.id}`}</div>
                      <div className="text-gray-600">
                        {att.content_type || "application/octet-stream"} · {att.size_bytes} bytes
                      </div>
                    </div>

                    <button
                      className="rounded-lg border px-3 py-1 text-sm hover:bg-gray-50 disabled:opacity-60"
                      onClick={() => downloadAttachment(att)}
                    >
                      Descargar
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* JSON crudo (temporal) */}
          <pre className="rounded-xl border p-4 overflow-auto text-sm">
            {JSON.stringify(data, null, 2)}
          </pre>
        </>
      )}
    </main>
  );
}

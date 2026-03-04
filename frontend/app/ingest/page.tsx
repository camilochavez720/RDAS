"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE!;

type IngestResponse = {
  created: boolean;
  detail?: string;
  diffusion_id?: string;
  alert?: { id: number; code: string; title: string };
};

function parseDiffusion(text: string) {
  const t = text || "";

  const pick = (re: RegExp) => {
    const m = t.match(re);
    return m?.[1]?.trim() || "";
  };

  const code =
    pick(/Código\s*Alerta\s*\n?\s*([A-Z]{2,3}\d{2}-\d{5})/i) ||
    pick(/Código\s*Alerta\s*[:\-]\s*([A-Z]{2,3}\d{2}-\d{5})/i);

  const incident_type =
    pick(/Tipo\s*de\s*Incidente\s*\n?\s*([^\n\r]+)/i) ||
    pick(/Tipo\s*de\s*Incidente\s*[:\-]\s*([^\n\r]+)/i);

  const tlp = (
    pick(/Clasificación\s*TLP\s*\n?\s*(TLP:\s*\w+)/i) ||
    pick(/Clasificación\s*TLP\s*[:\-]\s*(TLP:\s*\w+)/i)
  )
    .replace(/\s+/g, "")
    .toUpperCase()
    .replace("TLP:", "");

  const severityRaw = (
    pick(/Nivel\s*de\s*Severidad\s*[:\-]\s*([A-ZÁÉÍÓÚÑ]+)/i) ||
    pick(/Nivel\s*de\s*Severidad\s*\n?\s*([A-ZÁÉÍÓÚÑ]+)/i)
  )
    .toUpperCase()
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "");

  let title = pick(
    /Resumen\s*Ejecutivo\s*\n([\s\S]*?)\n(?:Detalles\s*Técnicos|Detalles\s*Tecnicos|Información\s*de\s*la\s*Alerta)/i
  );
  if (title) {
    title = title
      .split(/\n/)
      .map((s) => s.trim())
      .filter(Boolean)[0] || "";
    if (title.length > 90) title = title.slice(0, 90).trim() + "...";
  }

  const source_org =
    pick(/Fuente\s+original\s*:\s*([^\n\r]+)/i) ||
    pick(/Fuente\s+original\s*\n?\s*([^\n\r]+)/i) ||
    pick(/Fuente\s*:\s*([^\n\r]+)/i);

  const compiled_by =
    pick(/Recopilado\s+y\s+difundido\s+por\s*:\s*([^\n\r]+)/i) ||
    pick(/Recopilado\s+por\s*[:\-]?\s*([^\n\r]+)/i);

  const published_raw =
    pick(
      /Fecha\s+Publicación\s*[:\-]?\s*([0-9]{2}\/[0-9]{2}\/[0-9]{4}\s+[0-9]{2}:[0-9]{2})/i
    ) ||
    pick(
      /Fecha\s+Publicación\s*\n?\s*([0-9]{2}\/[0-9]{2}\/[0-9]{4}\s+[0-9]{2}:[0-9]{2})/i
    );

  const sevMap: Record<string, string> = {
    BAJO: "LOW",
    MEDIA: "MEDIUM",
    MEDIO: "MEDIUM",
    ALTO: "HIGH",
    CRITICO: "CRITICAL",
    CRITICA: "CRITICAL",
    CRITICAL: "CRITICAL",
    HIGH: "HIGH",
    MEDIUM: "MEDIUM",
    LOW: "LOW",
  };

  return {
    code,
    incident_type,
    tlp_original: tlp || "",
    severity: sevMap[severityRaw] || "",
    title,
    source_org,
    compiled_by,
    published_raw,
  };
}

export default function IngestPage() {
  const router = useRouter();
  const [token, setToken] = useState<string | null>(null);

  const [code, setCode] = useState("");
  const [title, setTitle] = useState("");
  const [incidentType, setIncidentType] = useState("");
  const [severity, setSeverity] = useState("LOW");
  const [tlpOriginal, setTlpOriginal] = useState("CLEAR");
  const [rawBody, setRawBody] = useState("");

  const [sourceOrg, setSourceOrg] = useState("");
  const [compiledBy, setCompiledBy] = useState("");
  const [publishedRaw, setPublishedRaw] = useState("");

  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [ok, setOk] = useState<IngestResponse | null>(null);
  

  useEffect(() => {
    const t = localStorage.getItem("access_token");
    if (!t) {
      router.push("/login");
      return;
    }
    setToken(t);
  }, [router]);

  async function submit() {
    if (!token) return;

    setErr(null);
    setOk(null);

    const payload = {
      alert: {
        code: code.trim(),
        title: title.trim(),
        incident_type: incidentType.trim(),
        severity,
        tlp_original: tlpOriginal,
        tlp_effective: tlpOriginal,
        source_org: sourceOrg.trim(),
        compiled_by: compiledBy.trim(),

      },
      diffusion: {
        direction: "IN",
        raw_format: "TEXT",
        raw_body: rawBody,
      },
    };

    // validación mínima cliente
    if (!payload.alert.code || !payload.alert.title || !payload.alert.incident_type) {
      setErr("Faltan campos: code, title, incident_type");
      return;
    }
    if (!payload.diffusion.raw_body.trim()) {
      setErr("Falta el snapshot (raw_body).");
      return;
    }

    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/alerts/ingest/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });

      // auth / permiso
      if (res.status === 401) {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        router.push("/login");
        return;
      }
      if (res.status === 403) {
        setErr("No autorizado: tu rol no puede hacer ingest.");
        return;
      }

      const data = (await res.json().catch(() => null)) as any;

      if (!res.ok) {
        setErr(data?.detail ?? `Error ${res.status}`);
        return;
      }

      setOk(data as IngestResponse);
    } catch (e: any) {
      setErr(e?.message ?? "Error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="p-6 max-w-3xl space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Ingestar difusión</h1>
        <button className="text-sm underline" onClick={() => router.push("/")}>
          Volver
        </button>
      </div>

      {err && <div className="text-sm text-red-600">{err}</div>}

      {ok?.alert && (
        <div className="rounded-xl border p-3 text-sm">
          <div>
            OK: {ok.created ? "creada" : "actualizada"} — {ok.alert.code} — {ok.alert.title}
          </div>
          {ok.detail && <div>Nota: {ok.detail}</div>}
          <button
            className="underline mt-2"
            onClick={() => router.push(`/alerts/${ok.alert!.id}`)}
          >
            Ver detalle
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <div>
          <label className="block text-sm mb-1">Código</label>
          <input className="w-full border rounded-lg p-2" value={code} onChange={(e) => setCode(e.target.value)} />
        </div>

        <div>
          <label className="block text-sm mb-1">Tipo de incidente</label>
          <input
            className="w-full border rounded-lg p-2"
            value={incidentType}
            onChange={(e) => setIncidentType(e.target.value)}
          />
        </div>

        <div className="md:col-span-2">
          <label className="block text-sm mb-1">Título</label>
          <input className="w-full border rounded-lg p-2" value={title} onChange={(e) => setTitle(e.target.value)} />
        </div>

        <div className="md:col-span-2">
            <label className="block text-sm mb-1">Fuente (source_org)</label>
            <input
            className="w-full border rounded-lg p-2"
            value={sourceOrg}
            onChange={(e) => setSourceOrg(e.target.value)}
            />
        </div>

        <div className="md:col-span-2">
            <label className="block text-sm mb-1">Recopilado por (compiled_by)</label>
            <input
            className="w-full border rounded-lg p-2"
            value={compiledBy}
            onChange={(e) => setCompiledBy(e.target.value)}
            />
        </div>

        <div className="md:col-span-2">
            <label className="block text-sm mb-1">Fecha publicación (texto)</label>
            <input
            className="w-full border rounded-lg p-2"
            value={publishedRaw}
            onChange={(e) => setPublishedRaw(e.target.value)}
            />
        </div>

        <div>
          <label className="block text-sm mb-1">Severidad</label>
          <select className="w-full border rounded-lg p-2" value={severity} onChange={(e) => setSeverity(e.target.value)}>
            <option value="LOW">LOW</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="HIGH">HIGH</option>
            <option value="CRITICAL">CRITICAL</option>
          </select>
        </div>

        <div>
          <label className="block text-sm mb-1">TLP</label>
          <select className="w-full border rounded-lg p-2" value={tlpOriginal} onChange={(e) => setTlpOriginal(e.target.value)}>
            <option value="CLEAR">CLEAR</option>
            <option value="GREEN">GREEN</option>
            <option value="AMBER">AMBER</option>
            <option value="RED">RED</option>
          </select>
        </div>
      </div>

      <div>
        <label className="block text-sm mb-1">Snapshot (raw_body)</label>
        <textarea
            className="w-full border rounded-lg p-2 min-h-[260px]"
            value={rawBody}
            onChange={(e) => {
                const v = e.target.value;
                setRawBody(v);

                // autopoblar sin pisar lo que ya escribiste
                const parsed = parseDiffusion(v);

                if (!code.trim() && parsed.code) setCode(parsed.code);
                if (!incidentType.trim() && parsed.incident_type) setIncidentType(parsed.incident_type);
                if (!title.trim() && parsed.title) setTitle(parsed.title);
                if (tlpOriginal === "CLEAR" && parsed.tlp_original) setTlpOriginal(parsed.tlp_original);
                if (severity === "LOW" && parsed.severity) setSeverity(parsed.severity);
                if (!sourceOrg.trim() && parsed.source_org) setSourceOrg(parsed.source_org);
                if (!compiledBy.trim() && parsed.compiled_by) setCompiledBy(parsed.compiled_by);
                if (!publishedRaw.trim() && parsed.published_raw) setPublishedRaw(parsed.published_raw);

            }}
            placeholder="Pega aquí la difusión completa..."
        />

      </div>

      <button
        disabled={loading}
        className="rounded-lg border p-2 hover:bg-gray-50 disabled:opacity-60"
        onClick={submit}
      >
        {loading ? "Guardando..." : "Guardar"}
      </button>
    </main>
  );
}

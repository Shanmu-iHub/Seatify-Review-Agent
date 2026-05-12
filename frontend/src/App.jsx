import { useState, useEffect, useCallback } from "react";

const API = "http://localhost:8000/api";

const fmt = (dt) => dt ? new Date(dt).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "—";

const Badge = ({ status }) => {
  const ok = status === "success";
  return (
    <span style={{
      display: "inline-flex", alignItems: "center", gap: 5, fontSize: 11,
      padding: "3px 10px", borderRadius: 20, fontWeight: 700, letterSpacing: 0.5,
      background: ok ? "#d1fae5" : "#fee2e2", color: ok ? "#065f46" : "#991b1b"
    }}>
      <span style={{ width: 6, height: 6, borderRadius: "50%", background: ok ? "#10b981" : "#ef4444" }} />
      {ok ? "SUCCESS" : "ERROR"}
    </span>
  );
};

const StatCard = ({ label, value, icon, color }) => (
  <div style={{
    background: "#fff", borderRadius: 14, padding: "20px 24px",
    boxShadow: "0 1px 4px rgba(0,0,0,0.07)", border: "1px solid #f1f5f9",
    display: "flex", alignItems: "center", gap: 16, minWidth: 160
  }}>
    <div style={{
      width: 46, height: 46, borderRadius: 12, background: color + "18",
      display: "flex", alignItems: "center", justifyContent: "center", fontSize: 22
    }}>{icon}</div>
    <div>
      <div style={{ fontSize: 26, fontWeight: 800, color: "#0f172a", lineHeight: 1 }}>{value}</div>
      <div style={{ fontSize: 12, color: "#64748b", marginTop: 3, fontWeight: 500 }}>{label}</div>
    </div>
  </div>
);

const Stars = ({ rating }) => "★".repeat(rating) + "☆".repeat(5 - rating);

export default function App() {
  const [tab, setTab] = useState("dashboard");
  const [products, setProducts] = useState([]);
  const [logs, setLogs] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [syncing, setSyncing] = useState(false);
  const [agentStatus, setAgentStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [productSyncing, setProductSyncing] = useState({});
  const [notification, setNotification] = useState(null);

  const showNotify = (msg, type = "success") => {
    setNotification({ msg, type });
    setTimeout(() => setNotification(null), 5000);
  };

  const fetchAll = useCallback(async () => {
    // 1. Check Agent Status (Independent)
    try {
      const sRes = await fetch(`${API}/status`).then(r => r.json());
      setAgentStatus(sRes);
    } catch {
      setAgentStatus(null);
    }

    // 2. Fetch Data (Doesn't affect "Online" status)
    try {
      const [pRes, lRes] = await Promise.all([
        fetch(`${API}/products`).then(r => r.json()),
        fetch(`${API}/logs`).then(r => r.json()),
      ]);
      setProducts(pRes.products || []);
      setLogs(lRes.logs || []);
    } catch (err) {
      console.error("Data fetch error:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchAll(); }, [fetchAll]);

  const triggerSync = async () => {
    setSyncing(true);
    await fetch(`${API}/sync/now`, { method: "POST" });
    setTimeout(() => { fetchAll(); setSyncing(false); }, 3000);
  };

  const loadReviews = async (product) => {
    setSelectedProduct(product);
    setTab("reviews");
    const res = await fetch(`${API}/reviews/${product.id}`).then(r => r.json());
    setReviews(res.reviews || []);
  };

  const syncProduct = async (product) => {
    setProductSyncing(prev => ({ ...prev, [product.id]: true }));
    try {
      const syncUrl = `${API}/sync/product/${product.id}`;
      console.log("Calling Sync URL:", syncUrl);
      const resp = await fetch(syncUrl, { method: "POST" });
      const res = await resp.json();
      
      console.log("Sync Response:", res);
      
      if (res.error || (Array.isArray(res) && res[0].error)) {
        const msg = res.error || res[0].error;
        showNotify(`❌ Error: ${msg}`, "error");
      } else if (res.message) {
        const icon = res.added > 0 ? "✅" : "ℹ️";
        showNotify(`${icon} ${res.message}`, res.added > 0 ? "success" : "info");
        fetchAll();
      } else {
        showNotify("⚠️ Received unexpected response from server", "error");
      }
    } catch (err) {
      console.error("Sync Exception:", err);
      showNotify("❌ Failed to trigger sync: " + err.message, "error");
    } finally {
      setProductSyncing(prev => ({ ...prev, [product.id]: false }));
    }
  };

  const totalReviews = logs.reduce((s, l) => s + (l.reviews_added || 0), 0);
  const lastSync = logs[0];
  const filteredProducts = products.filter(p =>
    p.name.toLowerCase().includes(search.toLowerCase()) ||
    (p.college_name || "").toLowerCase().includes(search.toLowerCase())
  );

  const sourceColor = { shiksha: "#6366f1", collegedunia: "#f59e0b", collegeindia: "#10b981" };

  return (
    <div style={{ fontFamily: "'DM Sans', system-ui, sans-serif", background: "#f8fafc", minHeight: "100vh", color: "#0f172a" }}>

      {/* Sidebar */}
      {notification && (
        <div style={{
          position: "fixed", top: 20, right: 20, zIndex: 1000,
          background: notification.type === "error" ? "#fee2e2" : "#dcfce7",
          color: notification.type === "error" ? "#991b1b" : "#166534",
          padding: "16px 24px", borderRadius: 12, boxShadow: "0 10px 15px -3px rgba(0,0,0,0.1)",
          border: `1px solid ${notification.type === "error" ? "#fecaca" : "#bbf7d0"}`,
          fontWeight: 600, fontSize: 14, minWidth: 300,
          animation: "slideIn 0.3s ease-out"
        }}>
          {notification.msg}
        </div>
      )}

      <div style={{
        position: "fixed", top: 0, left: 0, width: 220, height: "100vh",
        background: "#0f172a", display: "flex", flexDirection: "column", zIndex: 100
      }}>
        <div style={{ padding: "28px 20px 20px" }}>
          <div style={{ fontSize: 20, fontWeight: 800, color: "#fff", letterSpacing: -0.5 }}>🎓 ReviewAgent</div>
          <div style={{ fontSize: 11, color: "#64748b", marginTop: 3 }}>WooCommerce Auto-Reviews</div>
        </div>

        <div style={{ padding: "0 12px", flex: 1 }}>
          {[
            { id: "dashboard", icon: "⬛", label: "Dashboard" },
            { id: "products", icon: "📦", label: "Products" },
            { id: "logs", icon: "📋", label: "Sync Logs" },
          ].map(item => (
            <button key={item.id} onClick={() => setTab(item.id)} style={{
              width: "100%", textAlign: "left", padding: "10px 14px", borderRadius: 10,
              border: "none", cursor: "pointer", marginBottom: 4, display: "flex", alignItems: "center", gap: 10,
              background: tab === item.id ? "#1e293b" : "transparent",
              color: tab === item.id ? "#fff" : "#94a3b8",
              fontSize: 14, fontWeight: tab === item.id ? 600 : 400,
              transition: "all 0.15s"
            }}>
              <span>{item.icon}</span> {item.label}
            </button>
          ))}
        </div>

        {/* Status indicator */}
        <div style={{ padding: "16px 20px", borderTop: "1px solid #1e293b" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div style={{
              width: 8, height: 8, borderRadius: "50%",
              background: agentStatus ? "#10b981" : "#ef4444",
              boxShadow: agentStatus ? "0 0 6px #10b981" : "none"
            }} />
            <span style={{ fontSize: 12, color: agentStatus ? "#10b981" : "#ef4444", fontWeight: 600 }}>
              {agentStatus ? "Agent Online" : "Offline"}
            </span>
          </div>
          <div style={{ fontSize: 11, color: "#475569", marginTop: 4 }}>
            Syncs every 1 hour
          </div>
        </div>
      </div>

      {/* Main */}
      <div style={{ marginLeft: 220, padding: "32px 36px" }}>

        {/* Header */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 32 }}>
          <div>
            <h1 style={{ margin: 0, fontSize: 26, fontWeight: 800, letterSpacing: -0.5 }}>
              {tab === "dashboard" ? "Dashboard" : tab === "products" ? "Products" : tab === "logs" ? "Sync Logs" : `Reviews — ${selectedProduct?.name}`}
            </h1>
            <div style={{ fontSize: 13, color: "#64748b", marginTop: 4 }}>
              {lastSync ? `Last synced: ${fmt(lastSync.synced_at)}` : "No syncs yet"}
            </div>
          </div>
          <button onClick={triggerSync} disabled={syncing} style={{
            padding: "11px 22px", borderRadius: 10, border: "none", cursor: syncing ? "default" : "pointer",
            background: syncing ? "#94a3b8" : "#6366f1", color: "#fff",
            fontWeight: 700, fontSize: 14, display: "flex", alignItems: "center", gap: 8,
            transition: "all 0.2s", boxShadow: syncing ? "none" : "0 2px 8px #6366f140"
          }}>
            <span style={{ display: "inline-block", animation: syncing ? "spin 1s linear infinite" : "none" }}>⟳</span>
            {syncing ? "Syncing..." : "Sync Now"}
          </button>
        </div>

        {loading ? (
          <div style={{ textAlign: "center", padding: 60, color: "#94a3b8", fontSize: 16 }}>Loading...</div>
        ) : (

          <>
            {/* ── DASHBOARD ── */}
            {tab === "dashboard" && (
              <div>
                <div style={{ display: "flex", gap: 16, flexWrap: "wrap", marginBottom: 32 }}>
                  <StatCard icon="📦" label="Total Products" value={products.length} color="#6366f1" />
                  <StatCard icon="💬" label="Reviews Added" value={totalReviews} color="#10b981" />
                  <StatCard icon="🔄" label="Sync Runs" value={logs.length} color="#f59e0b" />
                  <StatCard icon="✅" label="Last Status" value={lastSync?.status === "success" ? "OK" : lastSync ? "ERR" : "—"} color="#06b6d4" />
                </div>

                <div style={{ background: "#fff", borderRadius: 14, padding: 24, boxShadow: "0 1px 4px rgba(0,0,0,0.07)", border: "1px solid #f1f5f9" }}>
                  <h3 style={{ margin: "0 0 16px", fontSize: 15, fontWeight: 700 }}>Recent Sync History</h3>
                  {logs.slice(0, 8).map(log => (
                    <div key={log.id} style={{
                      display: "flex", alignItems: "center", justifyContent: "space-between",
                      padding: "12px 0", borderBottom: "1px solid #f1f5f9", gap: 12
                    }}>
                      <div style={{ fontSize: 13, color: "#475569" }}>{fmt(log.synced_at)}</div>
                      <div style={{ fontSize: 13 }}>{log.products_checked} products checked</div>
                      <div style={{ fontSize: 13, fontWeight: 600, color: "#6366f1" }}>+{log.reviews_added} reviews</div>
                      <Badge status={log.status} />
                    </div>
                  ))}
                  {!logs.length && <div style={{ color: "#94a3b8", fontSize: 14 }}>No sync history yet. Click "Sync Now" to start.</div>}
                </div>
              </div>
            )}

            {/* ── PRODUCTS ── */}
            {tab === "products" && (
              <div>
                <input
                  placeholder="Search products or colleges..."
                  value={search}
                  onChange={e => setSearch(e.target.value)}
                  style={{
                    width: "100%", padding: "11px 16px", borderRadius: 10, border: "1.5px solid #e2e8f0",
                    fontSize: 14, marginBottom: 20, outline: "none", boxSizing: "border-box",
                    background: "#fff"
                  }}
                />
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))", gap: 16 }}>
                  {filteredProducts.map(p => (
                    <div key={p.id} style={{
                      background: "#fff", borderRadius: 14, padding: 20,
                      border: "1.5px solid #f1f5f9", boxShadow: "0 1px 4px rgba(0,0,0,0.05)",
                      transition: "box-shadow 0.15s"
                    }}>
                      <div style={{ fontSize: 15, fontWeight: 700, marginBottom: 6 }}>{p.name}</div>
                      <div style={{
                        display: "inline-flex", alignItems: "center", gap: 6,
                        background: "#f1f5f9", borderRadius: 8, padding: "4px 10px",
                        fontSize: 12, color: "#475569", marginBottom: 14
                      }}>
                        🏫 {p.college_name || "Unknown College"}
                      </div>
                      <div style={{ display: "flex", gap: 8 }}>
                        <button onClick={() => loadReviews(p)} style={{
                          flex: 1, padding: "8px 0", borderRadius: 8, border: "1.5px solid #6366f1",
                          background: "transparent", color: "#6366f1", fontWeight: 600, fontSize: 13,
                          cursor: "pointer"
                        }}>View Reviews</button>
                        <a href={p.permalink} target="_blank" rel="noreferrer" style={{
                          flex: 1, padding: "8px 0", borderRadius: 8, border: "1.5px solid #e2e8f0",
                          background: "transparent", color: "#64748b", fontWeight: 600, fontSize: 13,
                          cursor: "pointer", textAlign: "center", textDecoration: "none"
                        }}>Open ↗</a>
                      </div>
                      <button 
                        onClick={() => syncProduct(p)} 
                        disabled={productSyncing[p.id]}
                        style={{
                          width: "100%", marginTop: 10, padding: "9px 0", borderRadius: 8, 
                          border: "none", cursor: productSyncing[p.id] ? "default" : "pointer",
                          background: productSyncing[p.id] ? "#94a3b8" : "#10b981", 
                          color: "#fff", fontWeight: 700, fontSize: 13,
                          transition: "all 0.2s", display: "flex", alignItems: "center", justifyContent: "center", gap: 6
                        }}
                      >
                        {productSyncing[p.id] ? (
                          <><span style={{ display: "inline-block", animation: "spin 1s linear infinite" }}>⟳</span> Syncing...</>
                        ) : (
                          <>⚡ Add Reviews</>
                        )}
                      </button>
                    </div>
                  ))}
                  {!filteredProducts.length && (
                    <div style={{ color: "#94a3b8", padding: 40, textAlign: "center", gridColumn: "1/-1" }}>
                      No products found.
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* ── LOGS ── */}
            {tab === "logs" && (
              <div style={{ background: "#fff", borderRadius: 14, overflow: "hidden", border: "1px solid #f1f5f9", boxShadow: "0 1px 4px rgba(0,0,0,0.07)" }}>
                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
                  <thead>
                    <tr style={{ background: "#f8fafc", borderBottom: "1.5px solid #f1f5f9" }}>
                      {["#", "Synced At", "Products Checked", "Reviews Added", "Status"].map(h => (
                        <th key={h} style={{ padding: "13px 18px", textAlign: "left", fontWeight: 700, color: "#475569", fontSize: 12 }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {logs.map(log => (
                      <tr key={log.id} style={{ borderBottom: "1px solid #f8fafc" }}>
                        <td style={{ padding: "12px 18px", color: "#94a3b8" }}>{log.id}</td>
                        <td style={{ padding: "12px 18px" }}>{fmt(log.synced_at)}</td>
                        <td style={{ padding: "12px 18px" }}>{log.products_checked}</td>
                        <td style={{ padding: "12px 18px", fontWeight: 700, color: "#6366f1" }}>+{log.reviews_added}</td>
                        <td style={{ padding: "12px 18px" }}><Badge status={log.status} /></td>
                      </tr>
                    ))}
                    {!logs.length && (
                      <tr><td colSpan={5} style={{ padding: 40, textAlign: "center", color: "#94a3b8" }}>No logs yet.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            )}

            {/* ── REVIEWS ── */}
            {tab === "reviews" && (
              <div>
                <button onClick={() => setTab("products")} style={{
                  border: "none", background: "none", cursor: "pointer",
                  color: "#6366f1", fontWeight: 600, fontSize: 14, padding: 0, marginBottom: 20
                }}>← Back to Products</button>

                {reviews.length === 0 ? (
                  <div style={{ textAlign: "center", padding: 60, color: "#94a3b8" }}>
                    No reviews synced yet for this product.
                  </div>
                ) : (
                  <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                    {reviews.map(r => (
                      <div key={r.id} style={{
                        background: "#fff", borderRadius: 14, padding: 20,
                        border: "1px solid #f1f5f9", boxShadow: "0 1px 4px rgba(0,0,0,0.05)"
                      }}>
                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
                          <div style={{ fontWeight: 700, fontSize: 14 }}>{r.reviewer}</div>
                          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                            <span style={{ color: "#f59e0b", fontSize: 13 }}>{Stars(r)}</span>
                            {r.source_url ? (
                              <a href={r.source_url} target="_blank" rel="noreferrer" style={{
                                fontSize: 11, padding: "2px 8px", borderRadius: 20, fontWeight: 700,
                                background: (sourceColor[r.source] || "#6366f1") + "18",
                                color: sourceColor[r.source] || "#6366f1",
                                textDecoration: "none", display: "inline-flex", alignItems: "center", gap: 4
                              }}>
                                {r.source} <span style={{ fontSize: 10 }}>↗</span>
                              </a>
                            ) : (
                              <span style={{
                                fontSize: 11, padding: "2px 8px", borderRadius: 20, fontWeight: 700,
                                background: (sourceColor[r.source] || "#6366f1") + "18",
                                color: sourceColor[r.source] || "#6366f1"
                              }}>{r.source}</span>
                            )}
                          </div>
                        </div>
                        <p style={{ margin: 0, fontSize: 13, color: "#475569", lineHeight: 1.6 }}>{r.review}</p>
                        <div style={{ fontSize: 11, color: "#64748b", marginTop: 10, fontWeight: 500, display: "flex", alignItems: "center", gap: 5 }}>
                          📅 {r.review_date ? fmt(r.review_date) : fmt(r.added_at)}
                          {r.review_date && (
                            <span style={{ fontSize: 10, color: "#94a3b8", marginLeft: 4 }}>(original)</span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </div>

      <style>{`
        @keyframes spin { to { transform: rotate(360deg); } }
        @keyframes slideIn { from { transform: translateX(100%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }
        * { box-sizing: border-box; }
      `}</style>
    </div>
  );
}

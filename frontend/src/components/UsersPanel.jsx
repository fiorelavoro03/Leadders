import { useState, useEffect, useCallback } from "react";
import { UserPlus, Trash2, Loader2, ShieldCheck, KeyRound } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";
import { listUsers, createUser, deleteUser } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { toast } from "sonner";

export default function UsersPanel() {
  const { user } = useAuth();
  const [users, setUsers] = useState([]);
  const [form, setForm] = useState({ email: "", name: "", role: "consulente", password: "" });
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(() => listUsers().then(setUsers).catch(() => toast.error("Impossibile caricare gli utenti")), []);
  useEffect(() => { refresh(); }, [refresh]);

  const add = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await createUser({ ...form, password: form.password || null });
      toast.success("Utente autorizzato");
      setForm({ email: "", name: "", role: "consulente", password: "" });
      refresh();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Creazione non riuscita");
    } finally {
      setBusy(false);
    }
  };

  const remove = async (email) => {
    if (!window.confirm(`Revocare l'accesso a ${email}?`)) return;
    try {
      await deleteUser(email);
      toast.success("Accesso revocato");
      refresh();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Eliminazione non riuscita");
    }
  };

  return (
    <div data-testid="users-panel" className="grid lg:grid-cols-3 gap-6">
      <form onSubmit={add} className="rounded-xl bg-slate-900 border border-white/10 p-6 space-y-4">
        <div className="flex items-center gap-2">
          <UserPlus className="h-5 w-5 text-accent" />
          <h3 className="font-display font-semibold text-white">Autorizza consulente</h3>
        </div>
        <p className="text-xs text-slate-400">Inserisci l'email Google del consulente. La password è opzionale: senza password potrà accedere solo con Google.</p>
        <Input data-testid="user-email-input" type="email" required placeholder="email@gmail.com" value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })} className="bg-slate-950 border-white/10 text-white" />
        <Input data-testid="user-name-input" placeholder="Nome" value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })} className="bg-slate-950 border-white/10 text-white" />
        <Select value={form.role} onValueChange={(v) => setForm({ ...form, role: v })}>
          <SelectTrigger data-testid="user-role-select" className="bg-slate-950 border-white/10 text-white"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="consulente">Consulente</SelectItem>
            <SelectItem value="admin">Amministratore</SelectItem>
          </SelectContent>
        </Select>
        <Input data-testid="user-password-input" type="password" placeholder="Password (opzionale, min 8)" value={form.password}
          minLength={form.password ? 8 : undefined}
          onChange={(e) => setForm({ ...form, password: e.target.value })} className="bg-slate-950 border-white/10 text-white" />
        <Button data-testid="user-create-button" type="submit" disabled={busy} className="w-full gap-2 bg-accent hover:bg-accent/90 text-white">
          {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <UserPlus className="h-4 w-4" />} Autorizza
        </Button>
      </form>

      <div className="lg:col-span-2 rounded-xl border border-white/10 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-900 text-slate-400">
            <tr>
              <th className="text-left font-medium px-4 py-3">Utente</th>
              <th className="text-left font-medium px-4 py-3">Ruolo</th>
              <th className="text-left font-medium px-4 py-3 hidden sm:table-cell">Accesso</th>
              <th className="px-4 py-3" />
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.email} data-testid={`user-row-${u.email}`} className="border-t border-white/5">
                <td className="px-4 py-3">
                  <div className="font-medium text-white">{u.name || "—"}</div>
                  <div className="text-xs text-slate-500">{u.email}</div>
                </td>
                <td className="px-4 py-3">
                  <span className={`text-[10px] font-bold uppercase px-2 py-1 rounded border ${u.role === "admin" ? "bg-amber-100 text-amber-800 border-amber-300" : "bg-slate-800 text-slate-300 border-white/10"}`}>
                    {u.role}
                  </span>
                </td>
                <td className="px-4 py-3 text-xs text-slate-400 hidden sm:table-cell">
                  <span className="inline-flex items-center gap-1"><ShieldCheck className="h-3.5 w-3.5 text-emerald-400" /> Google</span>
                  {!u.google_only && (
                    <span className="inline-flex items-center gap-1 ml-3"><KeyRound className="h-3.5 w-3.5 text-sky-400" /> Password</span>
                  )}
                </td>
                <td className="px-4 py-3 text-right">
                  {u.email !== user?.email && (
                    <Button data-testid={`user-delete-${u.email}`} variant="ghost" size="icon" onClick={() => remove(u.email)}
                      className="text-slate-500 hover:text-rose-400">
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

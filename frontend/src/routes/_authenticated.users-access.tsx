import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { api, getApiErrorMessage } from "@/lib/api";
import { Button, Card, EmptyState, ErrorBox, Field, Modal, PageHeader, Spinner, StatusBadge, inputCls } from "@/components/ui-bits";
import { Plus, Trash2 } from "lucide-react";

export const Route = createFileRoute("/_authenticated/users-access")({
  component: UsersAccessPage,
});

type User = { id: number; first_name?: string; last_name?: string; email: string; role_id?: number | null; role: string; status: string; invitation_status: string };
type Permission = { id: number; module: string; action: string; code: string };
type Role = { id: number; name: string; description?: string | null; status: string; is_system_role: boolean; permissions: Permission[] };

function UsersAccessPage() {
  const [tab, setTab] = useState<"users" | "roles">("users");
  const [users, setUsers] = useState<User[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [permissions, setPermissions] = useState<Permission[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [userModal, setUserModal] = useState(false);
  const [roleModal, setRoleModal] = useState(false);
  const [userForm, setUserForm] = useState({ first_name: "", last_name: "", email: "", role_id: "" });
  const [roleForm, setRoleForm] = useState({ name: "", description: "", permission_ids: [] as number[] });

  function load() {
    setLoading(true);
    setError(null);
    Promise.all([api.get<User[]>("/team/users"), api.get<Role[]>("/roles"), api.get<Permission[]>("/permissions")])
      .then(([usersRes, rolesRes, permissionsRes]) => {
        setUsers(usersRes.data);
        setRoles(rolesRes.data);
        setPermissions(permissionsRes.data);
      })
      .catch((err) => setError(getApiErrorMessage(err, "Failed to load access data")))
      .finally(() => setLoading(false));
  }

  useEffect(load, []);

  const permissionsByModule = useMemo(() => {
    const grouped = new Map<string, Permission[]>();
    for (const permission of permissions) grouped.set(permission.module, [...(grouped.get(permission.module) ?? []), permission]);
    return Array.from(grouped.entries());
  }, [permissions]);

  async function createUser(e: FormEvent) {
    e.preventDefault();
    try {
      await api.post("/team/users", { ...userForm, role_id: Number(userForm.role_id) });
      toast.success("User created.");
      setUserModal(false);
      setUserForm({ first_name: "", last_name: "", email: "", role_id: "" });
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Create user failed"));
    }
  }

  async function createRole(e: FormEvent) {
    e.preventDefault();
    try {
      await api.post("/roles", roleForm);
      toast.success("Role created.");
      setRoleModal(false);
      setRoleForm({ name: "", description: "", permission_ids: [] });
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Create role failed"));
    }
  }

  async function deleteUser(user: User) {
    if (!confirm("Delete this user?")) return;
    try {
      await api.delete(`/team/users/${user.id}`);
      toast.success("User deleted.");
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Delete user failed"));
    }
  }

  async function deleteRole(role: Role) {
    if (!confirm("Delete this role?")) return;
    try {
      await api.delete(`/roles/${role.id}`);
      toast.success("Role deleted.");
      load();
    } catch (err) {
      toast.error(getApiErrorMessage(err, "Delete role failed"));
    }
  }

  function togglePermission(permissionId: number) {
    setRoleForm((current) => ({
      ...current,
      permission_ids: current.permission_ids.includes(permissionId)
        ? current.permission_ids.filter((id) => id !== permissionId)
        : [...current.permission_ids, permissionId],
    }));
  }

  return (
    <div>
      <PageHeader title="Users & Access" description="Team users, roles, and permission mappings." />
      <div className="mb-4 flex gap-2">
        <Button variant={tab === "users" ? "primary" : "secondary"} onClick={() => setTab("users")}>Users</Button>
        <Button variant={tab === "roles" ? "primary" : "secondary"} onClick={() => setTab("roles")}>Roles & Permissions</Button>
      </div>
      {loading ? <Spinner /> : error ? <ErrorBox error={error} onRetry={load} /> : tab === "users" ? (
        <Card className="overflow-hidden">
          <div className="p-4 border-b border-slate-200 flex justify-end"><Button onClick={() => setUserModal(true)}><Plus className="h-4 w-4" /> Add User</Button></div>
          {users.length === 0 ? <EmptyState title="No users" /> : (
            <table className="w-full text-sm">
              <thead className="bg-slate-50"><tr className="text-left text-xs text-slate-500 uppercase"><th className="px-4 py-3">User</th><th className="px-4 py-3">Role</th><th className="px-4 py-3">Status</th><th className="px-4 py-3">Invite</th><th className="px-4 py-3 text-right">Actions</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((user) => <tr key={user.id}><td className="px-4 py-3"><div className="font-medium">{user.first_name} {user.last_name}</div><div className="text-xs text-slate-500">{user.email}</div></td><td className="px-4 py-3">{user.role}</td><td className="px-4 py-3"><StatusBadge status={user.status} /></td><td className="px-4 py-3"><StatusBadge status={user.invitation_status} /></td><td className="px-4 py-3 text-right"><button onClick={() => deleteUser(user)} className="text-slate-500 hover:text-red-600"><Trash2 className="h-4 w-4 inline" /></button></td></tr>)}
              </tbody>
            </table>
          )}
        </Card>
      ) : (
        <Card className="overflow-hidden">
          <div className="p-4 border-b border-slate-200 flex justify-end"><Button onClick={() => setRoleModal(true)}><Plus className="h-4 w-4" /> Add Role</Button></div>
          {roles.length === 0 ? <EmptyState title="No roles" /> : (
            <table className="w-full text-sm">
              <thead className="bg-slate-50"><tr className="text-left text-xs text-slate-500 uppercase"><th className="px-4 py-3">Role</th><th className="px-4 py-3">Permissions</th><th className="px-4 py-3">Status</th><th className="px-4 py-3 text-right">Actions</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {roles.map((role) => <tr key={role.id}><td className="px-4 py-3"><div className="font-medium">{role.name}</div><div className="text-xs text-slate-500">{role.is_system_role ? "System" : "Custom"}</div></td><td className="px-4 py-3 text-slate-600">{role.permissions.length}</td><td className="px-4 py-3"><StatusBadge status={role.status} /></td><td className="px-4 py-3 text-right"><button disabled={role.is_system_role} onClick={() => deleteRole(role)} className="text-slate-500 hover:text-red-600 disabled:opacity-30"><Trash2 className="h-4 w-4 inline" /></button></td></tr>)}
              </tbody>
            </table>
          )}
        </Card>
      )}

      <Modal open={userModal} onClose={() => setUserModal(false)} title="Add User">
        <form onSubmit={createUser} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <Field label="First name"><input className={inputCls} required value={userForm.first_name} onChange={(e) => setUserForm({ ...userForm, first_name: e.target.value })} /></Field>
            <Field label="Last name"><input className={inputCls} required value={userForm.last_name} onChange={(e) => setUserForm({ ...userForm, last_name: e.target.value })} /></Field>
          </div>
          <Field label="Email"><input type="email" className={inputCls} required value={userForm.email} onChange={(e) => setUserForm({ ...userForm, email: e.target.value })} /></Field>
          <Field label="Role"><select className={inputCls} required value={userForm.role_id} onChange={(e) => setUserForm({ ...userForm, role_id: e.target.value })}><option value="">Select role...</option>{roles.filter((role) => role.status === "ACTIVE").map((role) => <option key={role.id} value={role.id}>{role.name}</option>)}</select></Field>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setUserModal(false)}>Cancel</Button><Button type="submit">Create</Button></div>
        </form>
      </Modal>

      <Modal open={roleModal} onClose={() => setRoleModal(false)} title="Add Role">
        <form onSubmit={createRole} className="space-y-3">
          <Field label="Name"><input className={inputCls} required value={roleForm.name} onChange={(e) => setRoleForm({ ...roleForm, name: e.target.value })} /></Field>
          <Field label="Description"><input className={inputCls} value={roleForm.description} onChange={(e) => setRoleForm({ ...roleForm, description: e.target.value })} /></Field>
          <div className="max-h-80 overflow-y-auto border border-slate-200 rounded-md p-3 space-y-3">
            {permissionsByModule.map(([module, modulePermissions]) => (
              <div key={module}>
                <div className="text-xs font-semibold text-slate-500 uppercase mb-2">{module}</div>
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                  {modulePermissions.map((permission) => (
                    <label key={permission.id} className="text-xs flex items-center gap-1">
                      <input type="checkbox" checked={roleForm.permission_ids.includes(permission.id)} onChange={() => togglePermission(permission.id)} />
                      {permission.action}
                    </label>
                  ))}
                </div>
              </div>
            ))}
          </div>
          <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setRoleModal(false)}>Cancel</Button><Button type="submit">Create Role</Button></div>
        </form>
      </Modal>
    </div>
  );
}

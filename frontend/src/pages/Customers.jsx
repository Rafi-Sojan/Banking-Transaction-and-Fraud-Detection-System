import { useEffect, useState } from "react";
import { api } from "../services/api";

const emptyForm = { full_name: "", email: "", phone: "", address: "" };

export default function Customers({ role }) {
  const [customers, setCustomers] = useState([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [form, setForm] = useState(emptyForm);
  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);
  const canCreate = role === "administrator";

  useEffect(() => {
    api.getCustomers().then(setCustomers).catch((err) => setError(err.message));
  }, []);

  const updateField = (event) => setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      const customer = await api.createCustomer({
        ...form,
        phone: form.phone.trim() || null,
        address: form.address.trim() || null,
      });
      setCustomers((current) => [...current, customer]);
      setForm(emptyForm);
      setSuccess(`${customer.full_name} was added as customer #${customer.customer_id}.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="page-stack">
      <div className="section-heading">
        <div><p className="eyebrow">IDENTITY</p><h2>Customers</h2></div>
        {canCreate && <button className="button primary" type="button" onClick={() => setShowForm((open) => !open)}>
          {showForm ? "Close form" : "Add customer"}
        </button>}
      </div>
      {error && <div className="error-banner" role="alert">{error}</div>}
      {success && <div className="result-banner" role="status"><div><strong>Customer created</strong><p>{success}</p></div></div>}
      {canCreate && showForm && (
        <section className="content-card creation-panel">
          <div><p className="eyebrow">NEW CUSTOMER</p><h3>Customer details</h3></div>
          <form className="form-grid" onSubmit={submit}>
            <label>Full name *<input name="full_name" value={form.full_name} onChange={updateField} maxLength="160" autoComplete="name" required /></label>
            <label>Email *<input name="email" type="email" value={form.email} onChange={updateField} maxLength="320" autoComplete="email" required /></label>
            <label>Phone<input name="phone" type="tel" value={form.phone} onChange={updateField} maxLength="32" autoComplete="tel" /></label>
            <label className="wide-field">Address<textarea name="address" value={form.address} onChange={updateField} maxLength="2000" /></label>
            <div className="wide-field"><button className="button primary" type="submit" disabled={saving}>{saving ? "Saving…" : "Create customer"}</button></div>
          </form>
        </section>
      )}
      <div className="card-grid">
        {customers.map((customer) => <article className="content-card" key={customer.customer_id}>
          <h3>{customer.full_name}</h3><p>{customer.email}</p>
          {customer.phone && <p>{customer.phone}</p>}
          <p className="muted">{customer.status} · customer #{customer.customer_id}</p>
        </article>)}
      </div>
      {!customers.length && !error && <div className="empty-state">No customers found.</div>}
    </div>
  );
}

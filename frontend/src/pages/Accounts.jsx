import { useEffect, useState } from "react";
import { api } from "../services/api";

const emptyForm = { customer_id: "", branch_id: "", account_type: "checking", currency_code: "USD" };

export default function Accounts({ role }) {
  const [accounts, setAccounts] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [branches, setBranches] = useState([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [form, setForm] = useState(emptyForm);
  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);
  const canCreate = role === "administrator";

  useEffect(() => {
    const requests = [api.getAccounts()];
    if (canCreate) requests.push(api.getCustomers(), api.getBranches());
    Promise.all(requests)
      .then(([accountRows, customerRows = [], branchRows = []]) => {
        setAccounts(accountRows);
        setCustomers(customerRows.filter((customer) => customer.status === "active"));
        setBranches(branchRows);
      })
      .catch((err) => setError(err.message));
  }, [canCreate]);

  const updateField = (event) => setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      const account = await api.createAccount({
        ...form,
        customer_id: Number(form.customer_id),
        branch_id: Number(form.branch_id),
      });
      setAccounts((current) => [account, ...current]);
      setForm(emptyForm);
      setSuccess(`Account ${account.account_number} was opened with a zero balance.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="page-stack">
      <div className="section-heading">
        <div><p className="eyebrow">LEDGER</p><h2>Accounts</h2></div>
        {canCreate && <button className="button primary" type="button" onClick={() => setShowForm((open) => !open)}>
          {showForm ? "Close form" : "Open account"}
        </button>}
      </div>
      {error && <div className="error-banner" role="alert">{error}</div>}
      {success && <div className="result-banner" role="status"><div><strong>Account opened</strong><p>{success}</p></div></div>}
      {canCreate && showForm && (
        <section className="content-card creation-panel">
          <div><p className="eyebrow">NEW BANK ACCOUNT</p><h3>Account details</h3></div>
          <form className="form-grid" onSubmit={submit}>
            <label>Customer *
              <select name="customer_id" value={form.customer_id} onChange={updateField} required>
                <option value="">Select an active customer</option>
                {customers.map((customer) => <option key={customer.customer_id} value={customer.customer_id}>{customer.full_name} · #{customer.customer_id}</option>)}
              </select>
            </label>
            <label>Branch *
              <select name="branch_id" value={form.branch_id} onChange={updateField} required>
                <option value="">Select a branch</option>
                {branches.map((branch) => <option key={branch.branch_id} value={branch.branch_id}>{branch.branch_name} · {branch.ifsc_code}</option>)}
              </select>
            </label>
            <label>Account type *
              <select name="account_type" value={form.account_type} onChange={updateField} required>
                <option value="checking">Checking</option><option value="savings">Savings</option>
                <option value="business">Business</option><option value="wallet">Wallet</option>
              </select>
            </label>
            <label>Currency code *<input name="currency_code" value={form.currency_code} onChange={updateField} minLength="3" maxLength="3" pattern="[A-Za-z]{3}" title="Enter a three-letter currency code, such as USD." required /></label>
            <p className="muted wide-field form-note">New accounts start at 0.00. Add funds through a recorded transaction.</p>
            <div className="wide-field"><button className="button primary" type="submit" disabled={saving || !customers.length || !branches.length}>
              {saving ? "Opening…" : "Create account"}
            </button></div>
            {!customers.length && <p className="muted wide-field form-note">Add an active customer before opening an account.</p>}
            {!branches.length && <p className="muted wide-field form-note">No branches are available in the database.</p>}
          </form>
        </section>
      )}
      <div className="card-grid">
        {accounts.map((account) => <article className="content-card account-card" key={account.account_id}>
          <span className="eyebrow">{account.account_type}</span><h3>{account.account_number}</h3>
          <strong>{account.currency_code} {account.balance}</strong>
          <p className="muted">{account.status} · customer #{account.customer_id} · account #{account.account_id}</p>
        </article>)}
      </div>
      {!accounts.length && !error && <div className="empty-state">No accounts found.</div>}
    </div>
  );
}

import React, { useEffect, useState } from "react"
import axios from "axios"

const API_BASE = "http://localhost:5000/api"

export default function AdminInvoicesPage() {
  const [invoices, setInvoices] = useState([])
  const [requests, setRequests] = useState([])
  const [form, setForm] = useState({ request_id: "", user_id: "", amount_total: "", currency: "EUR" })

  const token = localStorage.getItem("token")

  useEffect(() => {
    loadInvoices()
    loadRequests()
  }, [])

  const loadInvoices = async () => {
    const res = await axios.get(`${API_BASE}/admin/invoices`, {
      headers: { Authorization: `Bearer ${token}` }
    })
    setInvoices(res.data)
  }

  const loadRequests = async () => {
    const res = await axios.get(`${API_BASE}/admin/requests`, {
      headers: { Authorization: `Bearer ${token}` }
    })
    setRequests(res.data)
  }

  const handleCreate = async (e) => {
    e.preventDefault()
    await axios.post(`${API_BASE}/payments/invoices`, form, {
      headers: { Authorization: `Bearer ${token}` }
    })
    loadInvoices()
  }

  return (
    <div className="p-6">
      <h1 className="text-xl font-bold mb-4">Factures (Admin)</h1>

      {/* Formulaire de création */}
      <form onSubmit={handleCreate} className="space-y-3">
        <select value={form.request_id} onChange={e => setForm({...form, request_id: e.target.value})}>
          <option value="">-- Choisir une demande --</option>
          {requests.map(r => (
            <option key={r.request_id} value={r.request_id}>
              {r.dataset?.name} (user {r.user_id})
            </option>
          ))}
        </select>
        <input type="text" placeholder="Montant" value={form.amount_total}
          onChange={e => setForm({...form, amount_total: e.target.value})} />
        <input type="text" placeholder="Devise" value={form.currency}
          onChange={e => setForm({...form, currency: e.target.value})} />
        <button type="submit" className="bg-blue-600 text-white px-3 py-2 rounded">Créer facture</button>
      </form>

      {/* Liste factures */}
      <table className="w-full mt-6 border">
        <thead><tr><th>ID</th><th>User</th><th>Montant</th><th>Statut</th></tr></thead>
        <tbody>
          {invoices.map(inv => (
            <tr key={inv.invoice_id}>
              <td>{inv.invoice_id}</td>
              <td>{inv.user_id}</td>
              <td>{inv.amount_total} {inv.currency}</td>
              <td>{inv.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

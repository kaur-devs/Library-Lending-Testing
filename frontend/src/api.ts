// The typed client. Every call to the backend goes through here.

import type { Book, Fine, Loan } from './types';

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000';

// Librarian-only endpoints need this. Reading endpoints must not send it.
function librarianHeaders(): Record<string, string> {
  return {
    'Content-Type': 'application/json',
    'X-Role': 'librarian',
  };
}

async function unwrap<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`${response.status}: ${detail}`);
  }
  return (await response.json()) as T;
}

export async function listBooks(limit = 50): Promise<Book[]> {
  const response = await fetch(`${API_BASE}/books?limit=${limit}`);
  return unwrap<Book[]>(response);
}

export async function searchBooks(term: string): Promise<Book[]> {
  const response = await fetch(
    `${API_BASE}/books/search?q=${encodeURIComponent(term)}`,
  );
  return unwrap<Book[]>(response);
}

export async function addBook(book: Omit<Book, 'id' | 'copies_available'>): Promise<Book> {
  const response = await fetch(`${API_BASE}/books`, {
    method: 'POST',
    headers: librarianHeaders(),
    body: JSON.stringify(book),
  });
  return unwrap<Book>(response);
}

export async function borrowBook(bookId: number, memberId: number): Promise<Loan> {
  const response = await fetch(`${API_BASE}/loans`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ book_id: bookId, member_id: memberId }),
  });
  return unwrap<Loan>(response);
}

export async function returnLoan(loanId: number): Promise<Loan> {
  const response = await fetch(`${API_BASE}/loans/${loanId}/return`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
  });
  return unwrap<Loan>(response);
}

export async function loansForMember(memberId: number): Promise<Loan[]> {
  const response = await fetch(`${API_BASE}/loans/member/${memberId}`);
  return unwrap<Loan[]>(response);
}

export async function fineForLoan(loanId: number): Promise<Fine> {
  const response = await fetch(`${API_BASE}/loans/${loanId}/fine`);
  return unwrap<Fine>(response);
}

export interface BorrowerSummary {
  borrower_id: number;
  out_now: number;
  overdue_now: number;
  returned_ever: number;
  unpaid_paise: number;
}

export async function borrowerSummary(borrowerId: number): Promise<BorrowerSummary> {
  const response = await fetch(`${API_BASE}/loans/borrower/${borrowerId}/summary`);
  return unwrap<BorrowerSummary>(response);
}

// The borrower's name for the loans table, so a librarian does not have
// to look a number up. Falls back to the id when the name is absent.
export function borrowerLabel(loan: Loan): string {
  const named = (loan as any).borrower_name;
  return named ?? `#${(loan as any).borrower_id}`;
}

export function rupeesOwed(summary: BorrowerSummary): string {
  const paise = summary.unpaid_paise;
  return `${Math.floor(paise / 100)}.${String(paise % 100).padStart(2, '0')}`;
}

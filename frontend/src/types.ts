// The shapes the API returns.
//
// Written by hand to match backend/app/schemas.py. A field renamed there
// has to be renamed here in the same change, because nothing generates
// this file and nothing checks it against the server.

export interface Book {
  id: number;
  isbn: string;
  title: string;
  author: string;
  total_copies: number;
  copies_available: number;
}

export interface Loan {
  id: number;
  book_id: number;
  member_id: number;
  borrowed_at: string;
  due_at: string;
  returned_at: string | null;
}

export interface Fine {
  loan_id: number;
  amount_paise: number;
  days_late: number;
  paid: boolean;
}

export interface Reservation {
  id: number;
  book_id: number;
  member_id: number;
  created_at: string;
  filled_at: string | null;
  hold_hours: number;
}

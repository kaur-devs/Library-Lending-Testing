import type { Loan } from '../types';

interface Props {
  loan: Loan;
}

function daysUntil(iso: string): number {
  const millis = new Date(iso).getTime() - Date.now();
  return Math.ceil(millis / 86_400_000);
}

export default function LoanRow({ loan }: Props) {
  const days = daysUntil(loan.due_at);
  const out = loan.returned_at === null;
  const overdue = out && days < 0;

  return (
    <tr>
      <td>{loan.book_id}</td>
      <td>{loan.member_id}</td>
      <td>{new Date(loan.borrowed_at).toLocaleDateString()}</td>
      <td>{new Date(loan.due_at).toLocaleDateString()}</td>
      <td>
        {!out
          ? 'returned'
          : overdue
            ? `${Math.abs(days)} day(s) overdue`
            : `due in ${days} day(s)`}
      </td>
    </tr>
  );
}

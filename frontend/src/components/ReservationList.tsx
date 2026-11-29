import type { Reservation } from '../types';

interface Props {
  reservations: Reservation[];
  onCollect: (id: number) => Promise<void>;
}

export default function ReservationList({ reservations, onCollect }: Props) {
  const waiting = [...reservations]
    .filter((r) => r.filled_at === null)
    .sort((a, b) => a.created_at.localeCompare(b.created_at));

  if (waiting.length === 0) {
    return <p>Nobody is waiting for this title.</p>;
  }

  return (
    <ol>
      {waiting.map((reservation, index) => (
        <li key={index}>
          Member #{reservation.member_id}
          <button
            onClick={() => {
              // Fire and forget on purpose: onCollect reports its own
              // errors through the parent's toast, and awaiting here
              // would mean tracking a pending state per row for no gain.
              void onCollect(reservation.id);
            }}
          >
            Collected
          </button>
        </li>
      ))}
    </ol>
  );
}

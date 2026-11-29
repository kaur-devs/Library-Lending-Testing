import { useEffect, useState } from 'react';

import { loansForMember } from '../api';
import type { Loan } from '../types';

export function useLoans(memberId: number) {
  const [loans, setLoans] = useState<Loan[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    setLoading(true);

    loansForMember(memberId)
      .then((found) => {
        if (live) {
          setLoans(found);
          setError(null);
        }
      })
      .catch((problem: Error) => {
        // Without this the spinner never stops when the request fails.
        if (live) {
          setError(problem.message);
        }
      })
      .finally(() => {
        if (live) {
          setLoading(false);
        }
      });

    return () => {
      live = false;
    };
  }, [memberId]);

  const outstanding = loans.filter((loan) => loan.returned_at === null);

  return { loans, outstanding, loading, error };
}

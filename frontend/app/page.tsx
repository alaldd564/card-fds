import { Suspense } from "react";

import { ReviewDesk } from "@/components/review-desk";

export default function Page() {
  return (
    <Suspense>
      <ReviewDesk />
    </Suspense>
  );
}

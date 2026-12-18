import type { Metadata } from "next";
import { ReviewApp } from "@/components/review/ReviewApp";

export const metadata: Metadata = {
  title: "Transition Arena, Route DJ",
  robots: { index: false, follow: false },
};

export default function ReviewPage() {
  return <ReviewApp />;
}

import { SearchX } from "lucide-react";
export default function EmptyState({ onReset }) { return <section className="empty-state"><SearchX size={27} aria-hidden="true" /><div><h2>No records match these filters</h2><p>Try a broader date range or clear the service search.</p></div><button className="button button-secondary" type="button" onClick={onReset}>Reset filters</button></section>; }

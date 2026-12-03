import { AlertTriangle, RefreshCw } from "lucide-react";
export default function ErrorState({ message, onRetry }) { return <main className="state-page"><AlertTriangle size={34} className="error-icon" aria-hidden="true" /><h2>Dashboard unavailable</h2><p>{message}</p><button className="button button-primary" type="button" onClick={onRetry}><RefreshCw size={16} /> Try again</button></main>; }

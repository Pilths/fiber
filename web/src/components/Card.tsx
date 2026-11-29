export function Card(props: { id: string; title: string; className?: string; children: React.ReactNode }) {
  return (
    <section className={`card ${props.className ?? ""}`} aria-labelledby={props.id}>
      <div className="card-h items-center"><h2 id={props.id}>{props.title}</h2></div>
      {props.children}
    </section>
  );
}

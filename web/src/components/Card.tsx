type CardProps = { id: string; title: string; className?: string; action?: React.ReactNode; children: React.ReactNode };

export function Card(props: CardProps) {
  return (
    <section className={`card ${props.className ?? ""}`} aria-labelledby={props.id}>
      <div className="card-h items-center"><h2 id={props.id}>{props.title}</h2>{props.action}</div>
      {props.children}
    </section>
  );
}

import { groupCores, type Reservation } from "@/components/reservations/reservation";

function coreNumbers(cores: Reservation["cores"]) {
  return cores.map((core) => {
    if (!core.held) {
      return `${core.number} (released)`;
    }
    return core.in_service ? `${core.number} (in service)` : core.number;
  }).join(", ");
}

function releaseRequestedText(reservation: Reservation) {
  const requested = reservation.cores.filter((core) => reservation.release_requested_cores.includes(core.core_id));
  if (requested.length === 0) {
    return `${reservation.remaining_unassigned} not assigned`;
  }
  return requested.map((core) => core.number).join(", ");
}

// The core lines of a reservation: cores by count, named cores per segment and cores waiting for release.
// "card" (My reservations) uses small text and bold for the unassigned count; "row" (reservation details) shows the
// release line whenever a release is awaited.
export function ReservationSummary({ reservation, variant }: { reservation: Reservation; variant: "card" | "row" }) {
  const card = variant === "card";
  const lineClass = card ? "text-sm" : undefined;
  const remaining = `${reservation.remaining_unassigned} not assigned`;
  const showRelease = card ? reservation.release_requested_cores.length > 0 : reservation.awaiting === "release";
  return (
    <>
      {reservation.unassigned_cores > 0 && (
        <p className={lineClass}>
          {reservation.unassigned_segment}: {reservation.unassigned_cores} by count ·{" "}
          {card ? <strong>{remaining}</strong> : remaining}
        </p>
      )}
      {groupCores(reservation).map(([segment, cores]) => (
        <p key={segment} className={lineClass}>{segment}: {coreNumbers(cores)}</p>
      ))}
      {showRelease && <p className={lineClass}>Release requested: {releaseRequestedText(reservation)}</p>}
    </>
  );
}

import type { SystemProfile } from "../../types/assessment";

interface ProfileSectionProps {
  profile: SystemProfile;
  isMock: boolean;
}

export function ProfileSection({ profile, isMock }: ProfileSectionProps) {
  return (
    <div className="profile-section">
      {isMock && (
        <div className="section-header">
          <span className="badge subtle">Mock profile</span>
        </div>
      )}
      <dl className="summary-grid">
        {profile.system_name && (
          <>
            <dt>System name</dt>
            <dd>{profile.system_name}</dd>
          </>
        )}
        <dt>Purpose</dt>
        <dd>{profile.purpose}</dd>
        <dt>Domain</dt>
        <dd>{profile.domain}</dd>
        <dt>Output</dt>
        <dd>{profile.output}</dd>
        <dt>Autonomy level</dt>
        <dd>{profile.autonomy_level}</dd>
        <dt>Deployment context</dt>
        <dd>{profile.deployment_context}</dd>
        <dt>Evidence quality</dt>
        <dd>{profile.evidence_quality}</dd>
        <dt>Users</dt>
        <dd>{profile.users.length ? profile.users.join(", ") : "—"}</dd>
        <dt>Affected persons</dt>
        <dd>
          {profile.affected_persons.length
            ? profile.affected_persons.join(", ")
            : "—"}
        </dd>
        <dt>Input data</dt>
        <dd>{profile.input_data.length ? profile.input_data.join(", ") : "—"}</dd>
      </dl>
      {profile.missing_information.length > 0 && (
        <div className="subsection">
          <h3>Missing information</h3>
          <ul>
            {profile.missing_information.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

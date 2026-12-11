# Security and responsible use

CF-Agent is a local single-user research prototype. Bind the dashboard only to 127.0.0.1; do not expose it through tunnels, reverse proxies or shared hosts. Local Host/Origin checks and a per-process token mitigate cross-origin requests; they are not authentication against local processes. Keep API credentials in the environment; never commit them. Revoke any exposed credential.

Generated programs and test assets are untrusted. The runner uses an unprivileged, resource-limited, network-disabled container without host mounts. It is not a hardened adversarial sandbox: programs in a batch share a writable workspace and UID with the driver, and malicious programs may interfere with other cases or reports. Run only reviewed programs on a disposable machine/VM; never use this runner as a public judging service. The Kotlin archive is checked against the upstream release SHA-256 asset before extraction. This is a same-origin integrity check, not an independently pinned digest or signature. Docker base image digest pinning and full supply-chain verification remain open.

Model output and remote statements are untrusted. Verify candidate logic and independently review oracle/generator/validator. The local budget journal applies to study mode only; ordinary solver/repair calls have bounded output and no SDK retries but no aggregate spending cap. Provider billing may exceed local estimates. Use provider account controls separately.

Report vulnerabilities privately to the repository owner through an appropriate private GitHub channel. Do not include credentials or sensitive data in public issues. No independent penetration test or security certification has been performed.

Local HTTP requests now reject ambiguous framing and have a socket timeout. Non-ASCII invalid tokens are rejected rather than causing a comparison exception. The release workflow requires a successful main-branch push CI on the exact revision, uses job-scoped write permissions and disables checkout credential persistence. These measures do not make the service suitable for remote exposure.

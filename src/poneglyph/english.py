"""English words that mean the same task but that no suffix rule joins.

A skill is called "prepare-..." or "validate-...", a person or an agent types "preparation" or "json
validation". Cutting "-ation" by rule would also join station with state and mission with miss, so the pairs
are listed. The same goes for British and American spelling, and for closed compounds: an entry that writes
"sign-up" or "set up" has to be found with "signup" and "setup".
"""

from __future__ import annotations

import re

__all__ = ["SAME_WORD", "closed_compounds"]

# noun:verb
_NOUNS = """
    abandonment:abandon abstraction:abstract acceptance:accept acclimation:acclimate acknowledgement:acknowledge
    activation:activate adaptation:adapt adjustment:adjust admission:admit advertisement:advertise
    aeration:aerate aggregation:aggregate agreement:agree alignment:align allocation:allocate allowance:allow
    alteration:alter amendment:amend amplification:amplify analysis:analyze animation:animate
    annotation:annotate anonymization:anonymize appointment:appoint appraisal:appraise approval:approve
    assertion:assert assessment:assess assignment:assign attachment:attach attendance:attend attestation:attest
    attribution:attribute authentication:authenticate authorization:authorize automation:automate
    avoidance:avoid bisection:bisect blockage:block breakage:break calculation:calculate calibration:calibrate
    cancellation:cancel canonicalization:canonicalize caramelization:caramelize certification:certify
    choice:choose citation:cite clarification:clarify classification:classify coercion:coerce collation:collate
    collection:collect communication:communicate compaction:compact comparison:compare compensation:compensate
    compilation:compile compression:compress computation:compute concatenation:concatenate condensation:condense
    configuration:configure confirmation:confirm connection:connect consolidation:consolidate
    construction:construct consultation:consult containerization:containerize containment:contain
    contamination:contaminate conversion:convert correction:correct correlation:correlate
    corroboration:corroborate corrosion:corrode corruption:corrupt creation:create customization:customize
    declaration:declare decoration:decorate decryption:decrypt deduplication:deduplicate definition:define
    delegation:delegate deletion:delete delivery:deliver denial:deny deployment:deploy deprecation:deprecate
    derivation:derive desensitization:desensitize detachment:detach detection:detect digitization:digitize
    dilution:dilute disagreement:disagree disclosure:disclose disconnection:disconnect discussion:discuss
    disinfection:disinfect dismissal:dismiss disposal:dispose disruption:disrupt division:divide donation:donate
    dosage:dose drainage:drain duplication:duplicate electrical:electric emulation:emulate encryption:encrypt
    endorsement:endorse enforcement:enforce enhancement:enhance enumeration:enumerate erasure:erase
    escalation:escalate estimation:estimate evacuation:evacuate evaluation:evaluate evaporation:evaporate
    eviction:evict examination:examine exclusion:exclude execution:execute exemption:exempt
    exfiltration:exfiltrate exhaustion:exhaust expansion:expand experimentation:experiment expiration:expire
    explanation:explain exploitation:exploit exploration:explore explosion:explode extraction:extract
    failure:fail fermentation:ferment fertilization:fertilize finalization:finalize forfeiture:forfeit
    fragmentation:fragment generation:generate germination:germinate growth:grow hydration:hydrate
    identification:identify impersonation:impersonate implementation:implement improvement:improve
    inclusion:include infusion:infuse ingestion:ingest inhalation:inhale inheritance:inherit
    initialization:initialize injection:inject insertion:insert inspection:inspect installation:install
    insulation:insulate insurance:insure integration:integrate interaction:interact interception:intercept
    interpolation:interpolate interpretation:interpret interruption:interrupt invalidation:invalidate
    investment:invest invitation:invite irrigation:irrigate isolation:isolate iteration:iterate
    justification:justify leakage:leak legalization:legalize localization:localize loss:lose
    lubrication:lubricate maintenance:maintain management:manage measurement:measure memoization:memoize
    memorization:memorize migration:migrate minimization:minimize mitigation:mitigate modification:modify
    mutation:mutate navigation:navigate negotiation:negotiate neutralization:neutralize normalization:normalize
    notification:notify observation:observe optimization:optimize organization:organize orientation:orient
    overpayment:overpay pagination:paginate parallelization:parallelize parameterization:parameterize
    payment:pay personalization:personalize prediction:predict preference:prefer preparation:prepare
    prepayment:prepay preservation:preserve prevention:prevent prioritization:prioritize promotion:promote
    pronunciation:pronounce proposal:propose protection:protect pseudonymization:pseudonymize
    publication:publish purification:purify qualification:qualify quotation:quote reassignment:reassign
    reauthentication:reauthenticate recirculation:recirculate recognition:recognize recommendation:recommend
    recomputation:recompute reconnection:reconnect recovery:recover recursion:recurse redaction:redact
    redelivery:redeliver redirection:redirect reformulation:reformulate refrigeration:refrigerate refusal:refuse
    regeneration:regenerate registration:register regression:regress rehearsal:rehearse rehydration:rehydrate
    reimbursement:reimburse reinforcement:reinforce reinstallation:reinstall reinstatement:reinstate
    rejection:reject relaxation:relax relocation:relocate remediation:remediate removal:remove renewal:renew
    renormalization:renormalize renovation:renovate rental:rent repetition:repeat replacement:replace
    replenishment:replenish replication:replicate reservation:reserve resignation:resign restoration:restore
    restriction:restrict retirement:retire retrieval:retrieve reversal:reverse revision:revise rotation:rotate
    sanitization:sanitize seasonal:season segmentation:segment seizure:seize selection:select
    separation:separate serialization:serialize settlement:settle shipment:ship shrinkage:shrink
    simplification:simplify simulation:simulate solicitation:solicit solution:solve stabilization:stabilize
    standardization:standardize sterilization:sterilize storage:store submission:submit subscription:subscribe
    substitution:substitute subtraction:subtract suggestion:suggest summarization:summarize
    supervision:supervise suspension:suspend synchronization:synchronize termination:terminate
    tokenization:tokenize transcription:transcribe transformation:transform translation:translate
    treatment:treat truncation:truncate vaccination:vaccine validation:validate ventilation:ventilate
    verification:verify vibration:vibrate virtualization:virtualize visualization:visualize withdrawal:withdraw
"""
# British:American
_SPELLINGS = """
    ageing:aging aluminium:aluminum anaemia:anemia analyse:analyze anonymisation:anonymize anonymise:anonymize
    apologisation:apologize apologise:apologize artefact:artifact authorisation:authorize authorise:authorize
    behaviour:behavior cancelled:canceled cancelling:canceling canonicalisation:canonicalize
    canonicalise:canonicalize caramelisation:caramelize caramelise:caramelize catalogue:catalog
    categorisation:categorize categorise:categorize centre:center colour:color containerisation:containerize
    containerise:containerize criticisation:criticize criticise:criticize customisation:customize
    customise:customize defence:defense diarrhoea:diarrhea digitisation:digitize digitise:digitize
    emphasisation:emphasize emphasise:emphasize enquiry:inquiry enrol:enroll favourite:favorite
    fertilisation:fertilize fertilise:fertilize fibre:fiber finalisation:finalize finalise:finalize
    flavour:flavor fulfil:fulfill grey:gray initialisation:initialize initialise:initialize
    instalment:installment jewellery:jewelry kerb:curb labelled:labeled labelling:labeling labour:labor
    legalisation:legalize legalise:legalize licence:license litre:liter localisation:localize localise:localize
    manoeuvre:maneuver maximisation:maximize maximise:maximize memoisation:memoize memoise:memoize
    memorisation:memorize memorise:memorize metre:meter minimisation:minimize minimise:minimize
    modelling:modeling modernisation:modernize modernise:modernize moisturisation:moisturize
    moisturise:moisturize mould:mold mouldy:moldy neighbour:neighbor neutralisation:neutralize
    neutralise:neutralize normalisation:normalize normalise:normalize odour:odor optimisation:optimize
    optimise:optimize organisation:organize organise:organize paediatric:pediatric parallelisation:parallelize
    parallelise:parallelize parameterisation:parameterize parameterise:parameterize pasteurisation:pasteurize
    pasteurise:pasteurize personalisation:personalize personalise:personalize plough:plow
    prioritisation:prioritize prioritise:prioritize programme:program pseudonymisation:pseudonymize
    pseudonymise:pseudonymize pyjamas:pajamas randomisation:randomize randomise:randomize
    recognisation:recognize recognise:recognize sanitisation:sanitize sanitise:sanitize sceptical:skeptical
    serialisation:serialize serialise:serialize stabilisation:stabilize stabilise:stabilize
    standardisation:standardize standardise:standardize sterilisation:sterilize sterilise:sterilize
    summarisation:summarize summarise:summarize synchronisation:synchronize synchronise:synchronize
    theatre:theater tokenisation:tokenize tokenise:tokenize traveller:traveler travelling:traveling tyre:tire
    vapour:vapor virtualisation:virtualize virtualise:virtualize visualisation:visualize visualise:visualize
    winterisation:winterize winterise:winterize
"""
# word -> the word whose stem it shares (index_search.stem)
SAME_WORD = dict(pair.split(":") for pair in (_NOUNS + _SPELLINGS).split())

_CLOSED = frozenset("""
    backup breakdown buildup callback checkin checklist checkout cleanup cooldown countdown cutoff cutover dropdown
    dropoff fallback followup handoff handover kickoff layoff lineup lockdown lockout login logoff logon logout
    lookup makeup markup mockup payback payoff pickup playback popup printout pullup pushup rollback rollout rollover
    runoff setup shutdown signin signon signout signup situp slowdown spinoff standup startup takeover timeout
    touchup tradeoff turnover walkthrough warmup workaround workout wrapup writeoff
""".split())
_OPEN = re.compile(r"\b([a-z]{3,6})(?= (up|down|out|off|over|back|in|on|list|around|through)\b)")
_HYPHENED = re.compile(r"(?<![a-z0-9-])([a-z]{1,9})-([a-z]{2,9})(?![a-z0-9-])")


def closed_compounds(folded: str) -> list[str]:
    """The closed spelling of hyphenated words and phrasal verbs in a folded text: "sign-up" and "e-mail" give
    signup and email, "set up a router" gives setup."""
    found = [left + right for left, right in _HYPHENED.findall(folded)]
    found += [whole for left, right in _OPEN.findall(folded) if (whole := left + right) in _CLOSED]
    return found

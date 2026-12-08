# Pending feedback (collected 2026-11-10, do not build until the user says so)

## Video `functions` (video/build_video.py)
Done in the script, not yet rebuilt:
- [x] Tasks state the time unit ("t = 8 years", "t = 10 years").
- [x] Bottom band reserved for task boxes and answers; plots shrunk so nothing is covered.
- [x] Uniform font (mathtext dejavusans); Collett reference top right.
- [x] Silence after a viewer task cut from 9 s to 4.5 s (viewers pause the video themselves).

To do:
- [ ] Move the task band up: keep the bottom ~15 % free (player controls cover it when paused); task box at about y 0.16 to 0.26, plots above.
- [ ] "event free" must sound like one concept: send "event-free" to TTS only (samples in podcast/voice_samples/event_free_test.html; user has not picked yet).
- [ ] Hazard slide at ~5:08 (s_h stage 0): add a subtitle and a legend (yearly share vs h(t)). Check every slide has a subtitle saying what it shows.
- [ ] Derivative: on the hazard definition slide say the limit is the derivative idea, h(t) = F'(t)/S(t) = f(t)/S(t) (eq. 1.4, p. 12). On the cumulative hazard slides add h(t) = H'(t) (slope of H) with a small slope marker.
- [ ] Replace "link" with "relationship" (slide title "The link", summary "Link:", narration "the link that ties them together"): avoids confusion with GLM link functions.
- [ ] Etymology woven into the narration and a short line on the slide where the term is introduced: hazard (Old French hasard, a dice game; probably via Spanish azar from Arabic az-zahr "the die", disputed), survival (Latin super + vivere, to live beyond), cumulative (Latin cumulus, a heap), rate (pro rata parte), instantaneous (instans), force of mortality (actuarial name, Collett p. 11).

## Podcast (campfire)
- [ ] Voices: Arthur = am_santa, slower and/or lower (pick from voices2.html, nos. 2–5); Dana = af_river; child: user disliked all pitched voices; round 2 natural voices pending a pick (or turn the child into a 13-year-old, or drop).
- [ ] Gender dynamic: make it unexpected. Proposal awaiting answer: Dana = actuary/expert, Arthur = anxious retiree taking the course, teen = confident girl who falls into traps.
- [ ] Stronger campfire mood: fire being lit at the start, an opening ritual line, storytelling tone (history: life tables, early insurers), a log added mid-episode, wind/crickets, embers at the end, a question handed "to the fire".
- [ ] Etymology as part of the stories (see list above; censor: Latin censere, the Roman censor who ran the census).
- [ ] "event free" pronounced as one concept.

## Podcast player (_podcast.html)
- [ ] Back button 10 s (now −15 s, line 36, and lock screen line 115). Ask: keep −15 too? Forward stays +30?

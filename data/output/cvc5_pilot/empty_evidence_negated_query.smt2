(set-logic QF_UF)
(set-option :produce-proofs true)
; D=CausesDeath, I=IntentionToCauseDeath, Q=PrimaFacieMurder
(declare-fun D () Bool)
(declare-fun I () Bool)
(declare-fun Q () Bool)
(assert (=> (and D I) Q))
(assert (not Q))
(check-sat)

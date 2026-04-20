# ==============================================================================
# ARCHIVO: arhia_policy_engine.py — MOTOR DE POLÍTICAS ARHIA PARA PORT-MAS v3.0
# CONTIENE: INTEGRACIÓN DE LAS 9 POLÍTICAS OPA/REGO DE ARHIA HFL
# SIRVE PARA: REEMPLAZAR LÓGICA HARDCODEADA CON POLÍTICAS GOBERNADAS
# ==============================================================================
"""
Motor de Políticas ARHIA - Integración OPA/Rego
Implementa las 9 políticas de ARHIA HFL en PORT-MAS v3.0
"""
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from dataclasses import dataclass

logger = logging.getLogger("port-mas.arhia-policies")

# ── UMBRALES ARHIA (del archivo thresholds.json) ────────────────────────────

ARHIA_THRESHOLDS = {
    "max_cache_age_minutes": 15,
    "min_retention_days": 365,
    "var_low": 5000,
    "var_medium": 25000,
    "reliability_high": 0.92,
    "reliability_medium": 0.80,
    "reliability_low": 0.60,
    "decommitment_margin_threshold": 500,
    "max_fleet_age_years": 15,
    "min_carrier_reliability": 0.75,
    "gainshare_percentage": 0.15,
    "jurisdictions": {
        "SPRBUN": {"max_autonomy": 2, "phase": "pilot"},
        "SPRC": {"max_autonomy": 3, "phase": "production"},
        "TCBUEN": {"max_autonomy": 2, "phase": "pilot"},
        "SPRBAQ": {"max_autonomy": 2, "phase": "pilot"}
    },
    "var_confidence": {
        "default": {"SPRBUN": 0.95, "SPRC": 0.95, "TCBUEN": 0.95, "SPRBAQ": 0.95},
        "hazardous": {"SPRBUN": 0.99, "SPRC": 0.99, "TCBUEN": 0.99, "SPRBAQ": 0.99},
        "perishable": {"SPRBUN": 0.97, "SPRC": 0.97, "TCBUEN": 0.97, "SPRBAQ": 0.97}
    },
    "decreto659": {
        "max_dwell_hours": {
            "general": 120,
            "perishable": 48,
            "hazardous": 72,
            "flowers": 24
        }
    }
}

@dataclass
class PolicyDecision:
    """Resultado de evaluación de política ARHIA."""
    policy_id: str
    decision: str  # "allow", "deny", "escalate", "modify", "audit", "suspend"
    reason: str
    metadata: Dict[str, Any]
    timestamp: datetime
    
@dataclass
class ARHIAContext:
    """Contexto para evaluación de políticas ARHIA."""
    agent_id: str
    jurisdiction: str
    var_exposure: float
    reliability_score: float
    autonomy_level: int
    cargo_type: str
    container_id: str
    trace_id: str
    timestamp: datetime


class ARHIAPolicyEngine:
    """
    Motor de Políticas ARHIA - Implementa las 9 políticas OPA/Rego
    
    Políticas implementadas:
    - POL-1: Cache freshness enforcement
    - POL-2: Autonomy level governance  
    - POL-3: Event retention (365 days minimum)
    - POL-4: VaR confidence by jurisdiction/cargo
    - POL-5: Decommitment authorization
    - POL-M1: Decreto 659/2024 dwell time monitoring
    - POL-M2: Carrier qualification standards
    - POL-M3: Gain-share calculation audit
    - POL-M4: Jurisdictional autonomy ceiling
    """
    
    def __init__(self):
        self.thresholds = ARHIA_THRESHOLDS
        self.policy_cache = {}
        
    def evaluate_all_policies(self, context: ARHIAContext, action: Dict[str, Any]) -> List[PolicyDecision]:
        """Evalúa todas las políticas ARHIA aplicables."""
        decisions = []
        
        # POL-1: Cache Freshness
        if action.get("type") == "use_prediction":
            decisions.append(self._evaluate_pol1_cache_freshness(context, action))
            
        # POL-2: Autonomy Level
        decisions.append(self._evaluate_pol2_autonomy(context, action))
        
        # POL-3: Event Retention
        if action.get("type") == "purge_events":
            decisions.append(self._evaluate_pol3_retention(context, action))
            
        # POL-4: VaR Confidence
        if action.get("type") == "calculate_var":
            decisions.append(self._evaluate_pol4_var_confidence(context, action))
            
        # POL-5: Decommitment
        if action.get("type") == "decommit_carrier":
            decisions.append(self._evaluate_pol5_decommitment(context, action))
            
        # POL-M1: Decreto 659 Dwell Time
        decisions.append(self._evaluate_polm1_decreto659(context, action))
        
        # POL-M2: Carrier Qualification
        if action.get("type") == "select_carrier":
            decisions.append(self._evaluate_polm2_carrier_qualification(context, action))
            
        # POL-M3: Gain-Share Audit
        if action.get("type") == "calculate_gainshare":
            decisions.append(self._evaluate_polm3_gainshare_audit(context, action))
            
        # POL-M4: Jurisdictional Ceiling
        decisions.append(self._evaluate_polm4_jurisdictional_ceiling(context, action))
        
        return [d for d in decisions if d is not None]
    
    def _evaluate_pol1_cache_freshness(self, context: ARHIAContext, action: Dict[str, Any]) -> Optional[PolicyDecision]:
        """POL-1: Cache freshness enforcement for CDT predictions."""
        prediction = action.get("prediction", {})
        computed_at = prediction.get("computed_at", context.timestamp)
        
        cache_age_minutes = (context.timestamp - computed_at).total_seconds() / 60
        max_age = self.thresholds["max_cache_age_minutes"]
        
        if cache_age_minutes > max_age and context.var_exposure > self.thresholds["var_medium"]:
            return PolicyDecision(
                policy_id="POL-1",
                decision="deny",
                reason=f"CDT cache is {cache_age_minutes:.0f} min old (max: {max_age}) with VaR {context.var_exposure:.2f} > threshold",
                metadata={"cache_age_minutes": cache_age_minutes, "var_exposure": context.var_exposure},
                timestamp=context.timestamp
            )
        elif cache_age_minutes > max_age:
            return PolicyDecision(
                policy_id="POL-1",
                decision="modify",
                reason=f"Cache stale ({cache_age_minutes:.0f} min) but VaR acceptable - flag for re-inference",
                metadata={"cache_age_minutes": cache_age_minutes, "action": "schedule_re_inference"},
                timestamp=context.timestamp
            )
        
        return None
    
    def _evaluate_pol2_autonomy(self, context: ARHIAContext, action: Dict[str, Any]) -> PolicyDecision:
        """POL-2: Autonomy level = f(var, reliability, jurisdiction, context)."""
        # Calcular nivel base según VaR y confiabilidad
        if (context.var_exposure < self.thresholds["var_low"] and 
            context.reliability_score > self.thresholds["reliability_high"]):
            base_level = 3
        elif (context.var_exposure < self.thresholds["var_medium"] and 
              context.reliability_score > self.thresholds["reliability_medium"]):
            base_level = 2
        elif context.reliability_score > self.thresholds["reliability_low"]:
            base_level = 1
        else:
            base_level = 0
            
        # Aplicar techo jurisdiccional
        jurisdiction_info = self.thresholds["jurisdictions"].get(context.jurisdiction, {"max_autonomy": 2})
        ceiling = jurisdiction_info["max_autonomy"]
        effective_level = min(base_level, ceiling)
        
        required_level = action.get("required_autonomy_level", 2)
        
        if required_level > effective_level:
            return PolicyDecision(
                policy_id="POL-2",
                decision="deny",
                reason=f"Action requires level {required_level} but effective level is {effective_level} (base={base_level}, ceiling={ceiling})",
                metadata={"base_level": base_level, "ceiling": ceiling, "effective_level": effective_level},
                timestamp=context.timestamp
            )
        elif required_level == effective_level and context.var_exposure > self.thresholds["var_low"]:
            return PolicyDecision(
                policy_id="POL-2",
                decision="escalate",
                reason=f"Boundary action at level {effective_level} with elevated VaR ({context.var_exposure:.2f})",
                metadata={"effective_level": effective_level, "var_exposure": context.var_exposure},
                timestamp=context.timestamp
            )
        else:
            return PolicyDecision(
                policy_id="POL-2",
                decision="allow",
                reason=f"Action authorized at autonomy level {effective_level}",
                metadata={"effective_level": effective_level},
                timestamp=context.timestamp
            )
    
    def _evaluate_pol3_retention(self, context: ARHIAContext, action: Dict[str, Any]) -> Optional[PolicyDecision]:
        """POL-3: Event retention >= 365 days (append-only)."""
        event_age_days = action.get("event_age_days", 0)
        min_retention = self.thresholds["min_retention_days"]
        
        if event_age_days < min_retention:
            return PolicyDecision(
                policy_id="POL-3",
                decision="deny",
                reason=f"Cannot purge events younger than {min_retention} days (attempted: {event_age_days} days)",
                metadata={"event_age_days": event_age_days, "min_retention_days": min_retention},
                timestamp=context.timestamp
            )
        
        return None
    
    def _evaluate_pol4_var_confidence(self, context: ARHIAContext, action: Dict[str, Any]) -> Optional[PolicyDecision]:
        """POL-4: VaR confidence level by jurisdiction and cargo type."""
        cargo_levels = self.thresholds["var_confidence"].get(context.cargo_type, 
                                                           self.thresholds["var_confidence"]["default"])
        required_confidence = cargo_levels.get(context.jurisdiction, 0.95)
        current_confidence = action.get("confidence_level", 0.95)
        
        if current_confidence != required_confidence:
            return PolicyDecision(
                policy_id="POL-4",
                decision="modify",
                reason=f"Jurisdiction {context.jurisdiction} + cargo {context.cargo_type} requires {required_confidence:.2f} confidence",
                metadata={"original": current_confidence, "required": required_confidence},
                timestamp=context.timestamp
            )
        
        return None
    
    def _evaluate_pol5_decommitment(self, context: ARHIAContext, action: Dict[str, Any]) -> Optional[PolicyDecision]:
        """POL-5: Decommitment only if micro_penalty < var_delta AND autonomy >= 2."""
        micro_penalty = action.get("micro_penalty", 0)
        var_delta = action.get("var_delta", 0)
        
        if micro_penalty >= var_delta:
            return PolicyDecision(
                policy_id="POL-5",
                decision="deny",
                reason=f"Decommitment penalty ({micro_penalty:.2f}) >= VaR delta ({var_delta:.2f}). No financial benefit.",
                metadata={"micro_penalty": micro_penalty, "var_delta": var_delta},
                timestamp=context.timestamp
            )
        elif context.autonomy_level < 2:
            return PolicyDecision(
                policy_id="POL-5",
                decision="deny",
                reason=f"Decommitment requires autonomy >= 2, agent has {context.autonomy_level}. Escalate to human.",
                metadata={"autonomy_level": context.autonomy_level},
                timestamp=context.timestamp
            )
        else:
            delta = var_delta - micro_penalty
            if delta < self.thresholds["decommitment_margin_threshold"]:
                return PolicyDecision(
                    policy_id="POL-5",
                    decision="escalate",
                    reason=f"Decommitment marginal (benefit={delta:.2f} < margin threshold={self.thresholds['decommitment_margin_threshold']}). Human review recommended.",
                    metadata={"benefit": delta, "threshold": self.thresholds["decommitment_margin_threshold"]},
                    timestamp=context.timestamp
                )
        
        return None
    
    def _evaluate_polm1_decreto659(self, context: ARHIAContext, action: Dict[str, Any]) -> Optional[PolicyDecision]:
        """POL-M1: Decreto 659/2024 max dwell time monitoring."""
        predicted_dwell_hours = action.get("predicted_dwell_hours", 0)
        max_dwell = self.thresholds["decreto659"]["max_dwell_hours"].get(context.cargo_type, 120)
        
        if predicted_dwell_hours > max_dwell:
            return PolicyDecision(
                policy_id="POL-M1",
                decision="escalate",
                reason=f"Container {context.container_id} predicted dwell ({predicted_dwell_hours:.1f}h) exceeds Decreto 659 limit ({max_dwell}h) for {context.cargo_type} cargo",
                metadata={
                    "predicted_hours": predicted_dwell_hours,
                    "limit_hours": max_dwell,
                    "cargo_type": context.cargo_type,
                    "container_id": context.container_id
                },
                timestamp=context.timestamp
            )
        
        return None
    
    def _evaluate_polm2_carrier_qualification(self, context: ARHIAContext, action: Dict[str, Any]) -> Optional[PolicyDecision]:
        """POL-M2: Carrier must meet min_fleet_age and min_reliability_score."""
        carrier = action.get("carrier", {})
        fleet_age = carrier.get("fleet_age_years", 999)
        reliability = carrier.get("reliability_score", 0.0)
        
        max_age = self.thresholds["max_fleet_age_years"]
        min_reliability = self.thresholds["min_carrier_reliability"]
        
        if fleet_age > max_age or reliability < min_reliability:
            return PolicyDecision(
                policy_id="POL-M2",
                decision="deny",
                reason=f"Carrier {carrier.get('id', 'unknown')} fails qualification (fleet_age={fleet_age}, reliability={reliability:.2f})",
                metadata={"fleet_age": fleet_age, "reliability": reliability, "max_age": max_age, "min_reliability": min_reliability},
                timestamp=context.timestamp
            )
        
        return None
    
    def _evaluate_polm3_gainshare_audit(self, context: ARHIAContext, action: Dict[str, Any]) -> PolicyDecision:
        """POL-M3: Gain-share calculation audit trail."""
        billing = action.get("billing", {})
        dd_baseline = billing.get("dd_baseline", 0)
        dd_actual = billing.get("dd_actual", 0)
        dd_avoided = dd_baseline - dd_actual
        gainshare_pct = self.thresholds["gainshare_percentage"]
        fee = dd_avoided * gainshare_pct
        
        return PolicyDecision(
            policy_id="POL-M3",
            decision="audit",
            reason="Gain-share calculation recorded for audit trail",
            metadata={
                "period": billing.get("period", "unknown"),
                "dd_baseline_usd": dd_baseline,
                "dd_actual_usd": dd_actual,
                "dd_avoided_usd": dd_avoided,
                "gainshare_pct": gainshare_pct,
                "fee_usd": fee
            },
            timestamp=context.timestamp
        )
    
    def _evaluate_polm4_jurisdictional_ceiling(self, context: ARHIAContext, action: Dict[str, Any]) -> Optional[PolicyDecision]:
        """POL-M4: Jurisdictional ceiling for pilot terminals."""
        jurisdiction_info = self.thresholds["jurisdictions"].get(context.jurisdiction, {"max_autonomy": 2, "phase": "unknown"})
        max_autonomy = jurisdiction_info["max_autonomy"]
        phase = jurisdiction_info["phase"]
        
        if context.autonomy_level > max_autonomy:
            return PolicyDecision(
                policy_id="POL-M4",
                decision="deny",
                reason=f"Jurisdiction {context.jurisdiction} ({phase} phase) limits autonomy to {max_autonomy}, requested {context.autonomy_level}",
                metadata={"max_autonomy": max_autonomy, "phase": phase, "requested": context.autonomy_level},
                timestamp=context.timestamp
            )
        
        return None
    
    def get_effective_autonomy_level(self, context: ARHIAContext) -> int:
        """Calcula el nivel efectivo de autonomía según POL-2."""
        action = {"required_autonomy_level": 4}  # Máximo para calcular efectivo
        decision = self._evaluate_pol2_autonomy(context, action)
        return decision.metadata.get("effective_level", 2)
    
    def audit_policy_decisions(self, decisions: List[PolicyDecision]) -> Dict[str, Any]:
        """Genera registro de auditoría para decisiones de políticas."""
        audit_record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_policies_evaluated": len(decisions),
            "decisions_by_type": {},
            "escalations": [],
            "denials": [],
            "modifications": []
        }
        
        for decision in decisions:
            decision_type = decision.decision
            if decision_type not in audit_record["decisions_by_type"]:
                audit_record["decisions_by_type"][decision_type] = 0
            audit_record["decisions_by_type"][decision_type] += 1
            
            if decision_type == "escalate":
                audit_record["escalations"].append({
                    "policy": decision.policy_id,
                    "reason": decision.reason
                })
            elif decision_type == "deny":
                audit_record["denials"].append({
                    "policy": decision.policy_id,
                    "reason": decision.reason
                })
            elif decision_type == "modify":
                audit_record["modifications"].append({
                    "policy": decision.policy_id,
                    "reason": decision.reason,
                    "metadata": decision.metadata
                })
        
        return audit_record


# ── INSTANCIA GLOBAL ────────────────────────────────────────────────────────

arhia_policy_engine = ARHIAPolicyEngine()
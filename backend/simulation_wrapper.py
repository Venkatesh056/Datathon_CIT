"""
Claims Impact Simulation Wrapper
Applies extracted policy rules to synthetic claims dataset
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Any

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False
    logging.warning('pandas not available, simulation will use fallback')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('[SIMULATION]')


class SimulationEngine:
    """Run claims dataset through extracted policy rules"""

    CLAIMS_DATASET_PATH = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        '..',
        'database',
        'claims',
        'synthetic_claims.csv'
    )

    @staticmethod
    def run_impact_simulation(
        rules: List[Dict[str, Any]],
        source_name: str = 'Unknown'
    ) -> Dict[str, Any]:
        """
        Simulate impact of extracted rules on claims dataset

        Args:
            rules: List of extracted policy rules
            source_name: Name of policy source

        Returns:
            {
                'affected_claims_count': int,
                'affected_claims': [ids],
                'estimated_revenue_loss': float,
                'revenue_loss_percentage': float,
                'risk_level': 'LOW|MEDIUM|HIGH|CRITICAL',
                'rule_impact_breakdown': [rule analysis],
                'simulation_timestamp': ISO datetime,
                'dataset_stats': {
                    'total_claims': int,
                    'total_revenue': float
                }
            }
        """
        logger.info(f'Simulating impact for {source_name}: {len(rules)} rules')
        result = {
            'source': source_name,
            'rules_count': len(rules),
            'affected_claims_count': 0,
            'affected_claim_ids': [],
            'estimated_revenue_loss': 0.0,
            'revenue_loss_percentage': 0.0,
            'risk_level': 'LOW',
            'rule_impact_breakdown': [],
            'dataset_stats': {},
            'simulation_timestamp': datetime.now().isoformat()
        }

        try:
            if not HAS_PANDAS:
                logger.warning('pandas not available, using fallback simulation')
                return SimulationEngine._fallback_simulation(rules, result)

            if not os.path.exists(SimulationEngine.CLAIMS_DATASET_PATH):
                logger.warning(f'Claims dataset not found at {SimulationEngine.CLAIMS_DATASET_PATH}')
                return SimulationEngine._fallback_simulation(rules, result)

            # Load claims dataset
            logger.info(f'Loading claims dataset from {SimulationEngine.CLAIMS_DATASET_PATH}')
            df = pd.read_csv(SimulationEngine.CLAIMS_DATASET_PATH)

            # Store dataset stats
            result['dataset_stats'] = {
                'total_claims': len(df),
                'total_revenue': float(df['billed_amount'].sum()) if 'billed_amount' in df.columns else 0,
                'avg_claim': float(df['billed_amount'].mean()) if 'billed_amount' in df.columns else 0
            }

            # Track affected claims
            affected_claim_ids = set()
            total_revenue_loss = 0.0

            # Process each rule
            for rule in rules:
                logger.info(f'Processing rule: {rule.get("rule_id", "unknown")}')
                rule_impact = SimulationEngine._process_rule(df, rule)

                if rule_impact['affected_count'] > 0:
                    affected_claim_ids.update(rule_impact['affected_ids'])
                    total_revenue_loss += rule_impact['revenue_loss']

                result['rule_impact_breakdown'].append(rule_impact)

            # Finalize result
            result['affected_claims_count'] = len(affected_claim_ids)
            result['affected_claim_ids'] = list(affected_claim_ids)
            result['estimated_revenue_loss'] = total_revenue_loss
            result['revenue_loss_percentage'] = (
                (total_revenue_loss / result['dataset_stats']['total_revenue'] * 100)
                if result['dataset_stats']['total_revenue'] > 0 else 0
            )

            # Determine risk level
            result['risk_level'] = SimulationEngine._determine_risk_level(
                result['affected_claims_count'],
                result['estimated_revenue_loss'],
                result['dataset_stats']['total_revenue']
            )

            logger.info(
                f'Simulation complete: {result["affected_claims_count"]} claims affected, '
                f'${result["estimated_revenue_loss"]:,.0f} loss, {result["risk_level"]} risk'
            )

        except Exception as e:
            logger.error(f'Simulation error: {str(e)}')
            result['error'] = str(e)
            import traceback
            logger.error(traceback.format_exc())

        return result

    @staticmethod
    def _process_rule(df: 'pd.DataFrame', rule: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process single rule against claims dataset

        Args:
            df: Claims DataFrame
            rule: Extracted policy rule

        Returns:
            Rule impact analysis
        """
        rule_id = rule.get('rule_id', 'unknown')
        rule_type = rule.get('rule_type', '')
        procedure_code = rule.get('procedure_code')
        action = rule.get('action_on_violation', 'deny')
        severity = rule.get('severity', 'medium')

        impact = {
            'rule_id': rule_id,
            'rule_type': rule_type,
            'procedure_code': procedure_code,
            'affected_count': 0,
            'affected_ids': [],
            'revenue_loss': 0.0,
            'claims_percentage': 0.0,
            'severity': severity
        }

        # Find matching claims
        if procedure_code and 'cpt_code' in df.columns:
            # Match procedure code
            mask = df['cpt_code'].astype(str).str.contains(
                str(procedure_code).strip(),
                na=False,
                case=False
            )

            affected_df = df[mask]
            impact['affected_count'] = len(affected_df)
            impact['affected_ids'] = affected_df.index.tolist() if hasattr(affected_df.index, 'tolist') else []

            # Calculate revenue loss based on action
            if impact['affected_count'] > 0 and 'billed_amount' in df.columns:
                if action == 'deny':
                    # Full denial of claim
                    impact['revenue_loss'] = float(affected_df['billed_amount'].sum())
                elif action == 'require_auth':
                    # Assume 20% denial rate for auth failures
                    impact['revenue_loss'] = float(affected_df['billed_amount'].sum() * 0.20)
                elif action == 'require_docs':
                    # Assume 10% denial rate for doc failures
                    impact['revenue_loss'] = float(affected_df['billed_amount'].sum() * 0.10)
                else:
                    # Manual review: 5% loss
                    impact['revenue_loss'] = float(affected_df['billed_amount'].sum() * 0.05)

                impact['claims_percentage'] = (impact['affected_count'] / len(df) * 100)

        return impact

    @staticmethod
    def _determine_risk_level(
        affected_count: int,
        revenue_loss: float,
        total_revenue: float
    ) -> str:
        """
        Determine risk level based on impact metrics

        Thresholds:
        - CRITICAL: >25% of claims affected OR >$500k loss
        - HIGH: >10% of claims affected OR >$100k loss
        - MEDIUM: >5% of claims affected OR >$25k loss
        - LOW: any other impact
        - NONE: no impact
        """
        if affected_count == 0:
            return 'NONE'

        revenue_loss_threshold = total_revenue * 0.25
        if affected_count > total_revenue * 0.25 or revenue_loss > revenue_loss_threshold or revenue_loss > 500000:
            return 'CRITICAL'

        revenue_loss_threshold = total_revenue * 0.10
        if affected_count > total_revenue * 0.10 or revenue_loss > revenue_loss_threshold or revenue_loss > 100000:
            return 'HIGH'

        revenue_loss_threshold = total_revenue * 0.05
        if affected_count > total_revenue * 0.05 or revenue_loss > revenue_loss_threshold or revenue_loss > 25000:
            return 'MEDIUM'

        return 'LOW'

    @staticmethod
    def _fallback_simulation(
        rules: List[Dict[str, Any]],
        result: Dict
    ) -> Dict[str, Any]:
        """
        Fallback simulation when pandas not available or dataset missing

        Uses estimation: average CPT code affects ~100 claims at $250 each
        """
        logger.info('Running fallback simulation (no dataset available)')

        for rule in rules:
            rule_impact = {
                'rule_id': rule.get('rule_id', 'unknown'),
                'rule_type': rule.get('rule_type', ''),
                'procedure_code': rule.get('procedure_code'),
                'affected_count': 100 * (1 if rule.get('severity') == 'critical' else 0.5),
                'affected_ids': [],
                'revenue_loss': 25000 * (1 if rule.get('severity') == 'critical' else 0.5),
                'claims_percentage': 2.5,
                'severity': rule.get('severity', 'medium')
            }
            result['rule_impact_breakdown'].append(rule_impact)
            result['affected_claims_count'] += int(rule_impact['affected_count'])
            result['estimated_revenue_loss'] += rule_impact['revenue_loss']

        # Estimate dataset stats
        result['dataset_stats'] = {
            'total_claims': 4000,
            'total_revenue': 1000000,
            'avg_claim': 250
        }

        result['revenue_loss_percentage'] = (
            result['estimated_revenue_loss'] / result['dataset_stats']['total_revenue'] * 100
        )

        result['risk_level'] = SimulationEngine._determine_risk_level(
            result['affected_claims_count'],
            result['estimated_revenue_loss'],
            result['dataset_stats']['total_revenue']
        )

        return result


if __name__ == '__main__':
    # Test
    test_rules = [
        {
            'rule_id': 'test_rule_001',
            'rule_type': 'frequency_limit',
            'description': 'Test frequency limit',
            'procedure_code': '36415',
            'action_on_violation': 'deny',
            'severity': 'high'
        }
    ]

    result = SimulationEngine.run_impact_simulation(test_rules, 'TEST')
    print(json.dumps(result, indent=2, default=str))

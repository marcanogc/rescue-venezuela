"""
AI Engine for Rescate Venezuela
Uses Ollama (local) or NVIDIA NIM API for:
- Zone analysis and recommendations
- Missing person matching
- Supply distribution optimization
- Natural language queries via Telegram
"""

import logging
import json
from typing import Optional, List, Dict, Any
from datetime import datetime
import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class AIEngine:
    """
    AI Engine that connects to Ollama (local) or NVIDIA NIM API.
    Provides analysis and recommendations for rescue operations.
    """

    def __init__(self):
        self.provider = settings.AI_PROVIDER.lower().strip()
        self.ollama_host = settings.OLLAMA_HOST
        self.model_name = settings.AI_MODEL
        self.nvidia_model = settings.NVIDIA_MODEL
        self.nvidia_base_url = settings.NVIDIA_BASE_URL.rstrip("/")
        self.nvidia_api_key = settings.NVIDIA_API_KEY
        self.client = None
        self._init_client()

    def _init_client(self):
        """Initialize AI client according to configured provider."""
        if self.provider not in {"nvidia", "ollama"}:
            logger.warning("Unknown AI_PROVIDER '%s'. Falling back to ollama.", self.provider)
            self.provider = "ollama"

        if self.provider == "nvidia":
            if not self.nvidia_api_key:
                logger.warning("NVIDIA_API_KEY is missing. AI features disabled.")
                self.client = None
                return
            self.client = "nvidia"
            logger.info("AI Engine initialized with NVIDIA API at %s", self.nvidia_base_url)
            return

        try:
            from ollama import Client
            self.client = Client(host=self.ollama_host)
            logger.info(f"AI Engine initialized with Ollama at {self.ollama_host}")
        except ImportError:
            logger.warning("Ollama package not installed. AI features disabled.")
            self.client = None
        except Exception as e:
            logger.error(f"Failed to initialize Ollama client: {e}")
            self.client = None

    def is_available(self) -> bool:
        """Check if AI engine is available"""
        return self.client is not None

    async def _chat(self, prompt: str) -> str:
        """Send a prompt to the selected provider and return generated text."""
        if self.provider == "nvidia":
            payload = {
                "model": self.nvidia_model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
            }
            headers = {
                "Authorization": f"Bearer {self.nvidia_api_key}",
                "Content-Type": "application/json",
            }
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.nvidia_base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                return data.get("choices", [{}])[0].get("message", {}).get("content", "")

        response = self.client.chat(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.get("message", {}).get("content", "")

    async def analyze_zone(self, zone_name: str, zone_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze a zone and provide recommendations.
        
        Args:
            zone_name: Name of the zone
            zone_data: Aggregated data about the zone (damage reports, missing persons, supplies)
            
        Returns:
            Analysis with recommendations
        """
        if not self.is_available():
            return self._fallback_analysis(zone_name, zone_data)

        prompt = f"""
        Eres un asistente de coordinación de rescate en Venezuela después de un terremoto.
        
        Zona a analizar: {zone_name}
        
        Datos disponibles:
        - Reportes de daños: {json.dumps(zone_data.get('damage_reports', []), indent=2)}
        - Personas desaparecidas: {json.dumps(zone_data.get('missing_persons', []), indent=2)}
        - Necesidad de insumos: {json.dumps(zone_data.get('supplies', []), indent=2)}
        - Centros de acopio cercanos: {json.dumps(zone_data.get('collection_centers', []), indent=2)}
        - Refugios disponibles: {json.dumps(zone_data.get('shelters', []), indent=2)}
        
        Por favor, proporciona:
        1. Nivel de alerta (Bajo/Medio/Alto/Crítico)
        2. Prioridades de acción (lista numerada)
        3. Recomendaciones específicas para distribución de recursos
        4. Zonas que requieren atención inmediata
        5. Consejo adicional basado en la situación
        
        Responde en español, sé conciso y práctico.
        """

        try:
            analysis_text = await self._chat(prompt)
            
            return {
                "zone": zone_name,
                "analysis": analysis_text,
                "generated_at": datetime.utcnow().isoformat(),
                "model": self.nvidia_model if self.provider == "nvidia" else self.model_name,
                "provider": self.provider,
            }
        except Exception as e:
            logger.error(f"AI analysis failed: {e}")
            return self._fallback_analysis(zone_name, zone_data)

    async def match_missing_persons(
        self, 
        query_name: str, 
        candidates: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Use AI to find potential matches for missing persons.
        
        Args:
            query_name: Name to search for
            candidates: List of potential matches from database
            
        Returns:
            Ranked list of matches with confidence scores
        """
        if not self.is_available() or not candidates:
            return candidates

        prompt = f"""
        Eres un sistema de matching para personas desaparecidas en Venezuela.
        
        Nombre buscado: {query_name}
        
        Candidatos encontrados:
        {json.dumps(candidates, indent=2, ensure_ascii=False)}
        
        Analiza cada candidato y determina la probabilidad de que sea la misma persona.
        Considera: nombre completo, edad, género, cédula, ubicación.
        
        Responde SOLO con un JSON array con los mismos objetos, añadiendo un campo
        "confidence" (0.0 a 1.0) y "match_reason" (explicación breve).
        """

        try:
            result_text = await self._chat(prompt)
            # Try to parse JSON from response
            try:
                # Find JSON in response
                import re
                json_match = re.search(r'\[.*\]', result_text, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
            except:
                pass
            
            return candidates
        except Exception as e:
            logger.error(f"AI matching failed: {e}")
            return candidates

    async def optimize_supply_distribution(
        self,
        supplies: List[Dict[str, Any]],
        needs: List[Dict[str, Any]],
        logistics: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Optimize supply distribution using AI reasoning.
        
        Args:
            supplies: Available supplies
            needs: Needs by zone
            logistics: Available transport
            
        Returns:
            Distribution plan
        """
        if not self.is_available():
            return {"status": "AI not available", "plan": "Manual distribution required"}

        prompt = f"""
        Eres un planificador logístico para ayuda humanitaria en Venezuela.
        
        Insumos disponibles:
        {json.dumps(supplies, indent=2, ensure_ascii=False)}
        
        Necesidades por zona:
        {json.dumps(needs, indent=2, ensure_ascii=False)}
        
        Logística disponible:
        {json.dumps(logistics, indent=2, ensure_ascii=False)}
        
        Genera un plan de distribución óptimo que:
        1. Priorice zonas críticas
        2. Minimice tiempos de transporte
        3. Maximice el impacto de los recursos disponibles
        
        Responde en español con un plan concreto y accionable.
        """

        try:
            return {
                "status": "success",
                "plan": await self._chat(prompt),
                "generated_at": datetime.utcnow().isoformat(),
                "provider": self.provider,
                "model": self.nvidia_model if self.provider == "nvidia" else self.model_name,
            }
        except Exception as e:
            logger.error(f"AI optimization failed: {e}")
            return {"status": "error", "plan": f"AI unavailable: {str(e)}"}

    async def rescue_chat(self, user_message: str, context_data: Dict[str, Any]) -> Dict[str, Any]:
        """Chat assistant specialized for rescue coordination with operational context."""
        if not self.is_available():
            return {
                "status": "fallback",
                "reply": (
                    "IA no disponible en este momento. Puedes continuar registrando reportes y "
                    "consultar el mapa de calor mientras se restablece el servicio."
                ),
                "provider": "none",
                "model": "heuristic_fallback",
                "generated_at": datetime.utcnow().isoformat(),
            }

        prompt = f"""
        Eres un asistente de coordinacion de rescate para Venezuela.

        Tu rol:
        - Priorizar riesgos en zonas afectadas
        - Sugerir acciones concretas para equipos de campo
        - Responder de forma breve, clara y accionable
        - Alertar cuando la situacion sea critica

        Contexto operativo disponible (incluye datos relacionados con reportes via Telegram):
        {json.dumps(context_data, ensure_ascii=False, indent=2)}

        Consulta del coordinador:
        {user_message}

        Formato de respuesta:
        1) Respuesta principal en espanol
        2) Si aplica, lista corta de acciones inmediatas
        3) Si detectas riesgo alto, incluye una linea iniciando con "ALERTA:"
        """

        try:
            reply = await self._chat(prompt)
            return {
                "status": "success",
                "reply": reply,
                "provider": self.provider,
                "model": self.nvidia_model if self.provider == "nvidia" else self.model_name,
                "generated_at": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error("AI chat failed: %s", e)
            return {
                "status": "error",
                "reply": "No pude generar respuesta en este momento. Intenta nuevamente en unos segundos.",
                "provider": self.provider,
                "model": self.nvidia_model if self.provider == "nvidia" else self.model_name,
                "generated_at": datetime.utcnow().isoformat(),
            }

    def _fallback_analysis(self, zone_name: str, zone_data: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback analysis when AI is not available"""
        damage_count = len(zone_data.get('damage_reports', []))
        missing_count = len(zone_data.get('missing_persons', []))
        supply_needs = len(zone_data.get('supplies', []))

        # Simple heuristic analysis
        severity_score = (damage_count * 0.5 + missing_count * 0.3 + supply_needs * 0.2)
        
        if severity_score > 10:
            alert_level = "Crítico"
        elif severity_score > 5:
            alert_level = "Alto"
        elif severity_score > 2:
            alert_level = "Medio"
        else:
            alert_level = "Bajo"

        return {
            "zone": zone_name,
            "analysis": (
                f"📊 *Análisis de {zone_name}*\n\n"
                f"🚨 *Nivel de alerta:* {alert_level}\n\n"
                f"📋 *Datos disponibles:*\n"
                f"- Reportes de daños: {damage_count}\n"
                f"- Personas desaparecidas: {missing_count}\n"
                f"- Necesidad de insumos: {supply_needs}\n\n"
                f"💡 *Recomendación:* "
                f"{'Se requiere atención inmediata' if alert_level in ['Crítico', 'Alto'] else 'Monitorear situación'}\n\n"
                f"🔄 *Nota:* Configura un proveedor de IA para análisis más precisos "
                f"(NVIDIA API u Ollama local)."
            ),
            "generated_at": datetime.utcnow().isoformat(),
            "model": "heuristic_fallback",
        }


# Singleton instance
ai_engine = AIEngine()


async def get_ai_engine() -> AIEngine:
    """Dependency to get AI engine instance"""
    return ai_engine
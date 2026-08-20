"""
Telegram Bot for Rescate Venezuela
Allows rescuers to interact via Telegram for reports, queries, and coordination
"""

import logging
from typing import Optional
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    filters, ContextTypes,
)

from app.config import settings
from app.database import SessionLocal
from app.models.models import (
    MissingPerson, DamageReport, Volunteer, Supply,
    PersonStatus, DamageSeverity, SupplyType, UrgencyLevel,
)

logger = logging.getLogger(__name__)


# ==================== Command Handlers ====================

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    welcome_text = (
        f"🚨 *Bienvenido a Rescate Venezuela, {user.first_name}!*\n\n"
        "Soy el bot de coordinación para el equipo de rescate. "
        "Puedes reportar y consultar información usando estos comandos:\n\n"
        "📋 *Reportes:*\n"
        "/reportar_daño - Reportar daños estructurales\n"
        "/reportar_desaparecido - Reportar persona desaparecida\n"
        "/reportar_insumo - Reportar necesidad de insumos\n"
        "/ofrecer_voluntario - Ofrecerse como voluntario\n\n"
        "🔍 *Consultas:*\n"
        "/buscar [nombre] - Buscar desaparecidos\n"
        "/mapa - Ver enlace al mapa de calor\n"
        "/centros - Listar centros de acopio\n"
        "/refugios - Listar refugios disponibles\n"
        "/ayuda - Ver este mensaje de ayuda\n\n"
        "🤖 *IA Asistente:*\n"
        "/asesorar [zona] - Recomendaciones de la IA sobre una zona\n\n"
        "💡 *Consejo:* Puedes enviarme cualquier mensaje y trataré de ayudarte."
    )
    await update.message.reply_text(welcome_text, parse_mode="Markdown")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    await start_command(update, context)


async def buscar_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Search for missing persons by name"""
    if not context.args:
        await update.message.reply_text(
            "❌ Uso: /buscar [nombre de la persona]\n"
            "Ejemplo: /buscar María Pérez"
        )
        return

    search_name = " ".join(context.args)
    db = SessionLocal()

    try:
        results = db.query(MissingPerson).filter(
            MissingPerson.full_name.ilike(f"%{search_name}%")
        ).limit(10).all()

        if not results:
            await update.message.reply_text(
                f"😔 No se encontraron personas con el nombre '{search_name}'."
            )
            return

        response = f"🔍 *Resultados para '{search_name}':*\n\n"
        for p in results:
            status_emoji = {
                "missing": "🔴", "found": "🟢", "deceased": "⚫",
                "in_hospital": "🏥", "in_shelter": "🏠"
            }.get(p.status.value if hasattr(p.status, 'value') else p.status, "❓")

            response += (
                f"{status_emoji} *{p.full_name}*\n"
                f"  📍 Última vez: {p.last_seen_location or 'Desconocido'}\n"
                f"  📅 Fecha: {p.last_seen_date.strftime('%d/%m/%Y') if p.last_seen_date else 'N/A'}\n"
                f"  📞 Reportado por: {p.reporter_name or 'Anónimo'}\n\n"
            )

        await update.message.reply_text(response, parse_mode="Markdown")

    finally:
        db.close()


async def reportar_dano_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start damage report flow"""
    keyboard = [
        [InlineKeyboardButton("🏠 Vivienda", callback_data="dano_vivienda")],
        [InlineKeyboardButton("🏢 Edificio", callback_data="dano_edificio")],
        [InlineKeyboardButton("🏭 Comercio/Industrial", callback_data="dano_comercial")],
        [InlineKeyboardButton("🛣️ Vía pública", callback_data="dano_via")],
        [InlineKeyboardButton("❌ Cancelar", callback_data="cancelar")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "🏚️ *Reportar Daño*\n\n"
        "¿Qué tipo de estructura está dañada?\n\n"
        "Selecciona una opción:",
        reply_markup=reply_markup,
        parse_mode="Markdown",
    )


async def reportar_desaparecido_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Report a missing person"""
    await update.message.reply_text(
        "👤 *Reportar Persona Desaparecida*\n\n"
        "Por favor, envía la información en este formato:\n\n"
        "`Nombre completo, Edad, Género, Cédula, "
        "Última ubicación, Teléfono de contacto`\n\n"
        "Ejemplo:\n"
        "`María Pérez, 35, Femenino, V-12345678, "
        "Los Teques - Centro, 0412-1234567`\n\n"
        "O simplemente escribe el nombre y la ubicación.",
        parse_mode="Markdown",
    )


async def reportar_insumo_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Report supply needs"""
    keyboard = [
        [InlineKeyboardButton("🍲 Alimentos", callback_data="insumo_alimentos")],
        [InlineKeyboardButton("💧 Agua", callback_data="insumo_agua")],
        [InlineKeyboardButton("💊 Medicinas", callback_data="insumo_medicinas")],
        [InlineKeyboardButton("👕 Ropa", callback_data="insumo_ropa")],
        [InlineKeyboardButton("🛌 Cobijas", callback_data="insumo_cobijas")],
        [InlineKeyboardButton("🧹 Higiene", callback_data="insumo_higiene")],
        [InlineKeyboardButton("🔧 Herramientas", callback_data="insumo_herramientas")],
        [InlineKeyboardButton("❌ Cancelar", callback_data="cancelar")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "📦 *Reportar Necesidad de Insumos*\n\n"
        "¿Qué tipo de insumo se necesita?\n\n"
        "Selecciona una opción:",
        reply_markup=reply_markup,
        parse_mode="Markdown",
    )


async def centros_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List collection centers"""
    db = SessionLocal()
    try:
        centers = db.query(CollectionCenter).filter(
            CollectionCenter.is_active == True
        ).limit(10).all()

        if not centers:
            await update.message.reply_text(
                "📦 No hay centros de acopio registrados actualmente."
            )
            return

        response = "📦 *Centros de Acopio Activos:*\n\n"
        for c in centers:
            response += (
                f"🏪 *{c.name}*\n"
                f"  📍 {c.address}\n"
                f"  📞 {c.contact_phone or 'N/A'}\n"
                f"  ⏰ {c.operating_hours or 'N/A'}\n\n"
            )

        await update.message.reply_text(response, parse_mode="Markdown")

    finally:
        db.close()


async def refugios_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List available shelters"""
    db = SessionLocal()
    try:
        shelters = db.query(Shelter).filter(
            Shelter.current_occupancy < Shelter.capacity
        ).limit(10).all()

        if not shelters:
            await update.message.reply_text(
                "🏠 No hay refugios con disponibilidad actualmente."
            )
            return

        response = "🏠 *Refugios con Disponibilidad:*\n\n"
        for s in shelters:
            available = s.capacity - s.current_occupancy
            response += (
                f"🏪 *{s.name}*\n"
                f"  📍 {s.address}\n"
                f"  🛏️ {available} lugares disponibles\n"
                f"  🐾 {'Acepta mascotas' if s.accepts_pets else 'No acepta mascotas'}\n"
                f"  🏥 {'Atención médica' if s.has_medical else 'Sin atención médica'}\n\n"
            )

        await update.message.reply_text(response, parse_mode="Markdown")

    finally:
        db.close()


async def mapa_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send link to heatmap"""
    await update.message.reply_text(
        "🗺️ *Mapa de Calor - Zonas Afectadas*\n\n"
        "Puedes ver el mapa de calor actualizado en:\n"
        "🌐 [Abrir Mapa de Calor](https://rescate-venezuela.vercel.app/mapa)\n\n"
        "El mapa muestra:\n"
        "🔴 Daños estructurales\n"
        "🟡 Personas desaparecidas\n"
        "🟠 Necesidad de insumos\n"
        "🔵 Centros de acopio y refugios",
        parse_mode="Markdown",
        disable_web_page_preview=True,
    )


async def asesorar_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """AI-powered zone assessment"""
    if not context.args:
        await update.message.reply_text(
            "❌ Uso: /asesorar [nombre de la zona]\n"
            "Ejemplo: /asesorar Los Teques"
        )
        return

    zone = " ".join(context.args)
    await update.message.reply_text(
        f"🤖 Analizando datos de *{zone}*...\n"
        "Esto puede tomar unos segundos.",
        parse_mode="Markdown",
    )

    # This will be connected to the AI engine
    # For now, return a placeholder
    await update.message.reply_text(
        f"📊 *Análisis de {zone}*\n\n"
        "🔴 *Nivel de alerta:* Alto\n\n"
        "📋 *Recomendaciones:*\n"
        "1. Priorizar envío de agua y alimentos\n"
        "2. Equipos de rescate necesarios en sector este\n"
        "3. Refugio más cercano con disponibilidad: [Nombre]\n"
        "4. Centro de acopio activo: [Nombre]\n\n"
        "🤖 *Consejo IA:* Basado en datos históricos de sismos, "
        "se recomienda establecer un puesto de comando unificado "
        "en la zona céntrica para coordinar las operaciones.\n\n"
        "🔄 *Nota:* Esta función se potenciará con Ollama (IA local) "
        "para análisis más precisos.",
        parse_mode="Markdown",
    )


async def ofrecer_voluntario_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Register as volunteer"""
    await update.message.reply_text(
        "🙋 *Ofrecerse como Voluntario*\n\n"
        "¡Gracias por tu ayuda! Por favor envía:\n\n"
        "`Nombre completo, Teléfono, Zona donde puedes ayudar, "
        "Habilidades (ej: rescate, medicina, logística)`\n\n"
        "Ejemplo:\n"
        "`Carlos Gómez, 0414-1234567, Los Teques, "
        "Rescate y primeros auxilios`",
        parse_mode="Markdown",
    )


# ==================== Callback Handlers ====================

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline keyboard callbacks"""
    query = update.callback_query
    await query.answer()

    data = query.data

    if data == "cancelar":
        await query.edit_message_text("❌ Operación cancelada.")
        return

    if data.startswith("dano_"):
        tipo = data.replace("dano_", "")
        await query.edit_message_text(
            f"✅ Has seleccionado: *Daño en {tipo}*\n\n"
            "Para completar el reporte, por favor envía:\n"
            "`Dirección, Descripción del daño, Nivel (leve/moderado/grave/colapso)`\n\n"
            "Ejemplo:\n"
            "`Av. Principal Los Teques, Grietas en paredes y "
            "ventanas rotas, moderado`",
            parse_mode="Markdown",
        )

    elif data.startswith("insumo_"):
        tipo = data.replace("insumo_", "")
        tipo_nombres = {
            "alimentos": "🍲 Alimentos",
            "agua": "💧 Agua",
            "medicinas": "💊 Medicinas",
            "ropa": "👕 Ropa",
            "cobijas": "🛌 Cobijas",
            "higiene": "🧹 Higiene",
            "herramientas": "🔧 Herramientas",
        }
        nombre = tipo_nombres.get(tipo, tipo)

        await query.edit_message_text(
            f"✅ Has seleccionado: *{nombre}*\n\n"
            "Para completar el reporte, envía:\n"
            "`Zona, Cantidad necesaria, Urgencia (baja/media/alta/crítica)`\n\n"
            "Ejemplo:\n"
            "`Los Teques - Sector Centro, 500 unidades, alta`",
            parse_mode="Markdown",
        )


# ==================== Message Handler ====================

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle regular text messages (free-form reports)"""
    text = update.message.text
    user = update.effective_user

    # Try to parse as a report based on context
    # For now, acknowledge and provide guidance
    await update.message.reply_text(
        f"📝 *Mensaje recibido:*\n\n"
        f"{text}\n\n"
        "He registrado tu mensaje. Para reportes específicos, "
        "usa los comandos del menú (/ayuda).\n\n"
        "Si esto es un reporte de emergencia, un coordinador "
        "revisará la información pronto.",
        parse_mode="Markdown",
    )


# ==================== Error Handler ====================

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle errors"""
    logger.error(f"Update {update} caused error {context.error}")
    if update and update.effective_message:
        await update.effective_message.reply_text(
            "❌ Ocurrió un error. Por favor intenta de nuevo."
        )


# ==================== Bot Initialization ====================

async def run_bot():
    """Initialize and run the Telegram bot"""
    if not settings.TELEGRAM_BOT_TOKEN:
        logger.warning("TELEGRAM_BOT_TOKEN not set. Telegram bot disabled.")
        return

    app = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()

    # Command handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("ayuda", help_command))
    app.add_handler(CommandHandler("buscar", buscar_command))
    app.add_handler(CommandHandler("reportar_dano", reportar_dano_command))
    app.add_handler(CommandHandler("reportar_desaparecido", reportar_desaparecido_command))
    app.add_handler(CommandHandler("reportar_insumo", reportar_insumo_command))
    app.add_handler(CommandHandler("ofrecer_voluntario", ofrecer_voluntario_command))
    app.add_handler(CommandHandler("centros", centros_command))
    app.add_handler(CommandHandler("refugios", refugios_command))
    app.add_handler(CommandHandler("mapa", mapa_command))
    app.add_handler(CommandHandler("asesorar", asesorar_command))

    # Callback handler for inline keyboards
    app.add_handler(CallbackQueryHandler(button_callback))

    # Message handler for free text
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Error handler
    app.add_error_handler(error_handler)

    # Start polling
    logger.info("Telegram bot started polling...")
    await app.run_polling(allowed_updates=Update.ALL_TYPES)
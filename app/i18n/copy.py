"""All user-facing SMS copy, English and Spanish, about a 5th-grade reading level.

Keep each message under 320 characters (two SMS segments). tests/test_i18n.py enforces it.
Placeholders use str.format. A value may be a list to send several texts in a row.
"""

COPY: dict[str, dict[str, str | list[str]]] = {
    "welcome": {
        "en": (
            "Hi! This is Spotline, a free text line that helps you keep SNAP, Medicaid and "
            "other benefits.\nReply 1 for English.\nResponde 2 para español."
        ),
        "es": (
            "Hi! This is Spotline, a free text line that helps you keep SNAP, Medicaid and "
            "other benefits.\nReply 1 for English.\nResponde 2 para español."
        ),
    },
    "consent": {
        "en": (
            "Spotline will text you about your benefit deadlines and letters, a few texts a "
            "week at most. Msg & data rates may apply.\nReply YES to agree.\nReply STOP any "
            "time to end."
        ),
        "es": (
            "Spotline te enviará textos sobre tus fechas límite y cartas de beneficios, unos "
            "pocos por semana. Pueden aplicar tarifas de mensajes.\nResponde SI para aceptar.\n"
            "Responde STOP para terminar."
        ),
    },
    "consent_retry": {
        "en": "Reply YES to start, or STOP to end.",
        "es": "Responde SI para empezar, o STOP para terminar.",
    },
    "ask_name": {
        "en": "Great. What's your first name?",
        "es": "Perfecto. ¿Cuál es tu nombre?",
    },
    "ask_programs": {
        "en": (
            "Thanks {name}! Which benefits do you have now? Reply the numbers, like 1 2.\n"
            "1 SNAP (food)\n2 Medicaid (health)\n3 WIC\n4 TANF (cash)\n5 CCAP (child care)\n"
            "0 None yet"
        ),
        "es": (
            "¡Gracias {name}! ¿Qué beneficios tienes ahora? Responde los números, como 1 2.\n"
            "1 SNAP (comida)\n2 Medicaid (salud)\n3 WIC\n4 TANF (efectivo)\n"
            "5 CCAP (cuidado de niños)\n0 Ninguno todavía"
        ),
    },
    "ask_programs_retry": {
        "en": "Please reply with numbers from 0 to 5, like 1 2.",
        "es": "Responde con números del 0 al 5, como 1 2.",
    },
    "ask_renewal_date": {
        "en": (
            "When is your {program} renewal due? Reply the date, like 11/15.\n"
            "Reply SKIP if you don't know."
        ),
        "es": (
            "¿Cuándo vence tu renovación de {program}? Responde la fecha, como 11/15.\n"
            "Responde SKIP si no sabes."
        ),
    },
    "bad_date": {
        "en": "I didn't get that date. Reply like 11/15 or 11/15/2026, or SKIP.",
        "es": "No entendí la fecha. Responde como 11/15 o 11/15/2026, o SKIP.",
    },
    "renewal_recorded": {
        "en": (
            "Got it. Your {program} renewal is due {date}. I'll text you 30, 14, 7 and 2 days "
            "before."
        ),
        "es": (
            "Listo. Tu renovación de {program} vence el {date}. Te escribiré 30, 14, 7 y 2 "
            "días antes."
        ),
    },
    "renewal_skipped": {
        "en": "No problem. When a {program} letter comes, text me a photo and I'll find the date.",
        "es": (
            "No hay problema. Cuando llegue una carta de {program}, mándame una foto y yo "
            "encuentro la fecha."
        ),
    },
    "ask_age_band": {
        "en": (
            "Last one. How old is your youngest child living with you?\n1 Under 6\n"
            "2 Age 6 to 13\n3 Age 14 to 17\n4 18 or older\n5 No kids at home"
        ),
        "es": (
            "Última pregunta. ¿Qué edad tiene tu hijo menor que vive contigo?\n1 Menos de 6\n"
            "2 De 6 a 13\n3 De 14 a 17\n4 18 o más\n5 No hay niños en casa"
        ),
    },
    "ask_age_band_retry": {
        "en": "Please reply with a number from 1 to 5.",
        "es": "Responde con un número del 1 al 5.",
    },
    "onboarding_done": {
        "en": (
            "You're set, {name}! Text me any time:\nLETTER to send a photo of a notice\n"
            "HOURS to log work or volunteer hours\nDATES to see your deadlines\n"
            "HELP to reach a person"
        ),
        "es": (
            "¡Listo, {name}! Escríbeme cuando quieras:\nCARTA para mandar foto de un aviso\n"
            "HORAS para anotar horas de trabajo o voluntariado\nFECHAS para ver tus fechas "
            "límite\nAYUDA para hablar con una persona"
        ),
    },
    "menu": {
        "en": (
            "Text me:\nLETTER to send a photo of a notice\nHOURS to log work or volunteer "
            "hours\nDATES to see your deadlines\nADD to add a benefit\nHELP to reach a person"
        ),
        "es": (
            "Escríbeme:\nCARTA para mandar foto de un aviso\nHORAS para anotar horas\n"
            "FECHAS para ver tus fechas límite\nAGREGAR para agregar un beneficio\n"
            "AYUDA para hablar con una persona"
        ),
    },
    "work_rule_subject": {
        "en": (
            "With no child 13 or under at home, {program} asks for {hours} hours a month of "
            "work or volunteering, unless an exemption fits you (pregnancy, a disability, "
            "chronic homelessness). Text HOURS to track hours, or HELP if you think you're "
            "exempt. {disclaimer}"
        ),
        "es": (
            "Sin un hijo de 13 años o menos en casa, {program} pide {hours} horas al mes de "
            "trabajo o voluntariado, a menos que tengas una exención (embarazo, discapacidad, "
            "falta de vivienda crónica). Escribe HORAS para anotar horas, o AYUDA si crees que "
            "estás exento. {disclaimer}"
        ),
    },
    "work_rule_exempt": {
        "en": (
            "Good news: with a child 13 or under at home, the {program} {hours}-hour work rule "
            "does not apply to you right now. {disclaimer}"
        ),
        "es": (
            "Buena noticia: con un hijo de 13 años o menos en casa, la regla de {hours} horas "
            "de {program} no aplica para ti por ahora. {disclaimer}"
        ),
    },
    "work_rule_navigator": {
        "en": (
            "Whether the {program} work rule applies to you depends on your case type. "
            "{navigator_name} will check and text you. {disclaimer}"
        ),
        "es": (
            "Si la regla de trabajo de {program} aplica para ti depende de tu tipo de caso. "
            "{navigator_name} lo revisará y te escribirá. {disclaimer}"
        ),
    },
    "work_rule_not_yet": {
        "en": (
            "{program} will start asking for {hours} hours a month on {date}. I'll remind you "
            "before then. {disclaimer}"
        ),
        "es": (
            "{program} empezará a pedir {hours} horas al mes el {date}. Te lo recordaré antes. "
            "{disclaimer}"
        ),
    },
    "dates_none": {
        "en": "No deadlines saved yet. Text a photo of a letter, or text ADD to add a benefit.",
        "es": (
            "No hay fechas guardadas. Mándame una foto de una carta, o escribe AGREGAR para "
            "agregar un beneficio."
        ),
    },
    "dates_list": {
        "en": "Your deadlines:\n{lines}\nText a photo of any letter to update a date.",
        "es": "Tus fechas límite:\n{lines}\nMándame foto de cualquier carta para actualizar.",
    },
    "dates_line_known": {
        "en": "{program}: due {date} ({days} days)",
        "es": "{program}: vence {date} ({days} días)",
    },
    "dates_line_unknown": {
        "en": "{program}: date unknown",
        "es": "{program}: fecha desconocida",
    },
    "help": {
        "en": (
            "Spotline help. Text LETTER, HOURS, DATES or MENU. To reach a person: "
            "{navigator_name} at {navigator_phone}. Text STOP to end. Text DELETE to erase your "
            "data."
        ),
        "es": (
            "Ayuda de Spotline. Escribe CARTA, HORAS, FECHAS o MENU. Para hablar con una "
            "persona: {navigator_name} al {navigator_phone}. STOP para terminar. BORRAR para "
            "borrar tus datos."
        ),
    },
    "stop_ack": {
        "en": "You're unsubscribed from Spotline. No more texts. Text START to come back.",
        "es": "Te diste de baja de Spotline. No más textos. Escribe START para volver.",
    },
    "start_ack": {
        "en": "Welcome back to Spotline! Text MENU to see what I can do.",
        "es": "¡Bienvenido de nuevo a Spotline! Escribe MENU para ver qué puedo hacer.",
    },
    "delete_confirm": {
        "en": "This erases everything Spotline has about you. Reply DELETE YES to confirm.",
        "es": "Esto borra todo lo que Spotline tiene de ti. Responde BORRAR SI para confirmar.",
    },
    "delete_done": {
        "en": "Done. Your data has been erased. Text START any time to begin again.",
        "es": "Listo. Tus datos fueron borrados. Escribe START cuando quieras para empezar.",
    },
    "delete_cancel": {
        "en": "OK, nothing was erased.",
        "es": "OK, no se borró nada.",
    },
    "unknown": {
        "en": "Sorry, I didn't get that. Text MENU to see what I can do, or HELP for a person.",
        "es": (
            "Perdón, no entendí. Escribe MENU para ver qué puedo hacer, o AYUDA para una persona."
        ),
    },
    "language_switched": {
        "en": "OK, English from now on.",
        "es": "Listo, español de ahora en adelante.",
    },
    "finish_onboarding_first": {
        "en": "Let's finish setting up first.",
        "es": "Primero terminemos de configurar tu cuenta.",
    },
    "handoff_created": {
        "en": (
            "I've asked {navigator_name} to look at this. They'll text you soon. If you can't "
            "wait, call {navigator_phone}."
        ),
        "es": (
            "Le pedí a {navigator_name} que revise esto. Te escribirá pronto. Si no puedes "
            "esperar, llama al {navigator_phone}."
        ),
    },
    "ask_add_program": {
        "en": (
            "Which benefit do you want to add?\n1 SNAP\n2 Medicaid\n3 WIC\n4 TANF\n5 CCAP\n0 Cancel"
        ),
        "es": (
            "¿Qué beneficio quieres agregar?\n1 SNAP\n2 Medicaid\n3 WIC\n4 TANF\n5 CCAP\n0 Cancelar"
        ),
    },
    "already_have_program": {
        "en": "You already have {program} saved. Text DATES to see it.",
        "es": "Ya tienes {program} guardado. Escribe FECHAS para verlo.",
    },
    "cancelled": {
        "en": "OK, cancelled.",
        "es": "OK, cancelado.",
    },
    "reminder_t30": {
        "en": (
            "Hi {name}, your {program} renewal is due {date}, 30 days from now. {how} "
            "Questions? Text HELP."
        ),
        "es": (
            "Hola {name}, tu renovación de {program} vence el {date}, en 30 días. {how} "
            "¿Preguntas? Escribe AYUDA."
        ),
    },
    "reminder_t14": {
        "en": (
            "{name}, 2 weeks left: your {program} renewal is due {date}. If you got the "
            "renewal letter, text me a photo and I'll tell you what to do."
        ),
        "es": (
            "{name}, faltan 2 semanas: tu renovación de {program} vence el {date}. Si "
            "recibiste la carta, mándame una foto y te digo qué hacer."
        ),
    },
    "reminder_t7": {
        "en": (
            "{name}, 1 week left for your {program} renewal, due {date}. Done already? "
            "Reply DONE. Need help? Call {phone} or text HELP."
        ),
        "es": (
            "{name}, falta 1 semana para tu renovación de {program}, vence el {date}. "
            "¿Ya la hiciste? Responde LISTO. ¿Necesitas ayuda? Llama al {phone} o escribe AYUDA."
        ),
    },
    "reminder_t2": {
        "en": (
            "{name}, your {program} renewal is due in 2 days ({date}). If you miss it your "
            "benefits can stop. {navigator_name} can help today: {navigator_phone}."
        ),
        "es": (
            "{name}, tu renovación de {program} vence en 2 días ({date}). Si la pierdes, tus "
            "beneficios pueden parar. {navigator_name} te puede ayudar hoy: {navigator_phone}."
        ),
    },
    "letter_prompt": {
        "en": "Take a photo of the whole letter in good light and send it here.",
        "es": "Toma una foto de toda la carta con buena luz y mándala aquí.",
    },
    "letter_unreadable": {
        "en": (
            "I couldn't read that one. Try a photo of the whole page in good light, with no "
            "fingers over the text."
        ),
        "es": (
            "No pude leer esa. Intenta una foto de toda la página con buena luz, sin dedos "
            "sobre el texto."
        ),
    },
    "letter_result": {
        "en": (
            "This is a {program} {kind}.\nWhat to do: {action}\n{deadline}\nQuestions: call "
            "{phone}.\n{disclaimer}"
        ),
        "es": (
            "Esta es una {kind} de {program}.\nQué hacer: {action}\n{deadline}\nPreguntas: "
            "llama al {phone}.\n{disclaimer}"
        ),
    },
    "letter_deadline": {
        "en": "Deadline: {date}.",
        "es": "Fecha límite: {date}.",
    },
    "letter_no_deadline": {
        "en": "No deadline is printed on it.",
        "es": "No tiene fecha límite impresa.",
    },
    "letter_date_saved": {
        "en": "I saved {date} as your {program} renewal date and set your reminders.",
        "es": "Guardé el {date} como tu fecha de renovación de {program} y puse recordatorios.",
    },
    "program_unknown": {
        "en": "benefits",
        "es": "beneficios",
    },
    "notice_type_renewal": {"en": "renewal notice", "es": "carta de renovación"},
    "notice_type_request_for_info": {
        "en": "request for documents",
        "es": "solicitud de documentos",
    },
    "notice_type_approval": {"en": "approval letter", "es": "carta de aprobación"},
    "notice_type_denial": {"en": "denial letter", "es": "carta de negación"},
    "notice_type_termination": {
        "en": "notice that benefits are ending",
        "es": "aviso de que los beneficios terminan",
    },
    "notice_type_appointment": {"en": "appointment notice", "es": "aviso de cita"},
    "notice_type_other": {"en": "letter", "es": "carta"},
    "hours_status": {
        "en": (
            "{month} so far: {logged} of {required} hours logged, {verified} confirmed by a site."
        ),
        "es": "{month} hasta ahora: {logged} de {required} horas anotadas, {verified} confirmadas.",
    },
    "hours_ask_amount": {
        "en": (
            "How many hours did you work or volunteer? Reply a number, like 4. Add a date "
            "if it wasn't today, like 4 10/12.\nReply PROOF for a letter of your hours."
        ),
        "es": (
            "¿Cuántas horas trabajaste o hiciste voluntariado? Responde un número, como 4. "
            "Agrega la fecha si no fue hoy, como 4 10/12.\nResponde PRUEBA para una carta."
        ),
    },
    "hours_bad_amount": {
        "en": "Reply a number of hours between 1 and 24, like 4 or 2.5.",
        "es": "Responde un número de horas entre 1 y 24, como 4 o 2.5.",
    },
    "hours_ask_activity": {
        "en": "What kind?\n1 Work (paid)\n2 Volunteer\n3 Training or school",
        "es": "¿De qué tipo?\n1 Trabajo (pagado)\n2 Voluntariado\n3 Capacitación o escuela",
    },
    "hours_ask_site": {
        "en": "Where?\n{sites}\n{other} Somewhere else (type the name)",
        "es": "¿Dónde?\n{sites}\n{other} Otro lugar (escribe el nombre)",
    },
    "hours_ask_site_name": {
        "en": "Type the name of the place.",
        "es": "Escribe el nombre del lugar.",
    },
    "hours_logged_pending": {
        "en": (
            "Logged {hours} hours at {site}. I texted them to confirm. You're at {logged} of "
            "{required} this month."
        ),
        "es": (
            "Anoté {hours} horas en {site}. Les mandé un texto para confirmar. Vas en {logged} "
            "de {required} este mes."
        ),
    },
    "hours_logged_no_site": {
        "en": (
            "Logged {hours} hours. You're at {logged} of {required} this month. Keep pay stubs "
            "or a signed note as proof."
        ),
        "es": (
            "Anoté {hours} horas. Vas en {logged} de {required} este mes. Guarda talones de "
            "pago o una nota firmada como prueba."
        ),
    },
    "site_verify_request": {
        "en": (
            "Spotline: {name} logged {hours} {activity} hours at {site} on {date}. Can you "
            "confirm? Reply YES or NO. Thank you for helping families keep their benefits."
        ),
        "es": (
            "Spotline: {name} anotó {hours} horas de {activity} en {site} el {date}. ¿Puede "
            "confirmar? Responda YES o NO. Gracias por ayudar a las familias."
        ),
    },
    "site_verify_thanks": {
        "en": "Thanks, recorded.",
        "es": "Gracias, registrado.",
    },
    "site_verify_retry": {
        "en": "Please reply YES to confirm or NO if these hours are not right.",
        "es": "Responda YES para confirmar o NO si las horas no son correctas.",
    },
    "hours_confirmed": {
        "en": "{site} confirmed your {hours} hours. {verified} of {required} confirmed this month.",
        "es": "{site} confirmó tus {hours} horas. {verified} de {required} confirmadas este mes.",
    },
    "hours_denied": {
        "en": (
            "{site} could not confirm {hours} hours. {navigator_name} will follow up with "
            "you. The hours stay logged but unconfirmed."
        ),
        "es": (
            "{site} no pudo confirmar {hours} horas. {navigator_name} te contactará. Las "
            "horas quedan anotadas pero sin confirmar."
        ),
    },
    "hours_proof_ready": {
        "en": "Here is your hours record for this month. Show it to your caseworker.",
        "es": "Aquí está tu registro de horas de este mes. Muéstraselo a tu trabajador social.",
    },
    "hours_proof_none": {
        "en": "No hours logged this month yet. Text HOURS to add some.",
        "es": "Todavía no hay horas este mes. Escribe HORAS para agregar.",
    },
    "greeting": {
        "en": "Hi {name}! Send me a photo of a letter, or just tell me what you need.",
        "es": "¡Hola {name}! Mándame una foto de una carta, o dime qué necesitas.",
    },
    "intent_confirm": {
        "en": "Sounds like you want to {action}. Reply 1 for that, or MENU to see everything.",
        "es": "Parece que quieres {action}. Responde 1 para eso, o MENU para ver todo.",
    },
    "intent_label_decode_letter": {
        "en": "send a photo of a letter",
        "es": "mandar foto de una carta",
    },
    "intent_label_log_hours": {"en": "log hours", "es": "anotar horas"},
    "intent_label_hours_status": {"en": "check your hours", "es": "ver tus horas"},
    "intent_label_proof_letter": {
        "en": "get your hours record",
        "es": "recibir tu registro de horas",
    },
    "intent_label_show_dates": {"en": "see your deadlines", "es": "ver tus fechas límite"},
    "intent_label_add_program": {"en": "add a benefit", "es": "agregar un beneficio"},
    "intent_label_update_child_age": {
        "en": "update your child's age",
        "es": "actualizar la edad de tu hijo",
    },
    "intent_label_ask_question": {"en": "ask a question", "es": "hacer una pregunta"},
    "intent_label_talk_to_person": {"en": "reach a person", "es": "hablar con una persona"},
    "intent_label_set_goal": {"en": "look for opportunities", "es": "buscar oportunidades"},
    "child_age_updated": {
        "en": "Got it, your youngest is {band}. Here's what that means for your benefits:",
        "es": "Listo, tu hijo menor tiene {band}. Esto es lo que significa para tus beneficios:",
    },
    "question_forwarded": {
        "en": "Good question. I've sent it to {navigator_name}, who will text you back.",
        "es": "Buena pregunta. Se la envié a {navigator_name}, que te responderá por texto.",
    },
    "goal_noted": {
        "en": "Noted: you're looking for {goal}. I'll text you when something fits.",
        "es": "Anotado: buscas {goal}. Te escribiré cuando haya algo que encaje.",
    },
    "undo_hint": {
        "en": "Reply NO to fix.",
        "es": "Responde NO para corregir.",
    },
    "undo_benefit_removed": {
        "en": "OK, I removed {program}. Text ADD to try again.",
        "es": "OK, quité {program}. Escribe AGREGAR para intentar de nuevo.",
    },
    "undo_date_restored": {
        "en": "OK, I put your {program} date back the way it was. Text DATES to check.",
        "es": "OK, dejé tu fecha de {program} como estaba. Escribe FECHAS para revisar.",
    },
    "undo_hours_removed": {
        "en": "OK, I removed those {hours} hours. Text HOURS to log them again.",
        "es": "OK, quité esas {hours} horas. Escribe HORAS para anotarlas de nuevo.",
    },
    "undo_band_restored": {
        "en": "OK, I put your youngest back to {band}.",
        "es": "OK, dejé a tu hijo menor en {band}.",
    },
    "undo_nothing": {
        "en": "Nothing to undo. Text MENU to see what I can do.",
        "es": "No hay nada que deshacer. Escribe MENU para ver qué puedo hacer.",
    },
    "question_also_forwarded": {
        "en": (
            "Since it depends on your case, I also sent this to {navigator_name} to double-check."
        ),
        "es": "Como depende de tu caso, también se lo envié a {navigator_name} para revisarlo.",
    },
    "navigator_reply": {
        "en": "From {navigator_name}: {message}",
        "es": "De {navigator_name}: {message}",
    },
    "nudge": {
        "en": (
            "{name}, something that may fit you: {title}. {description} Reply YES for how to "
            "apply, or NO to skip."
        ),
        "es": (
            "{name}, algo que puede servirte: {title}. {description} Responde YES para saber "
            "cómo aplicar, o NO para saltar."
        ),
    },
    "nudge_details": {
        "en": "{title}: {how}{deadline} {navigator_name} can help you apply: {navigator_phone}.",
        "es": (
            "{title}: {how}{deadline} {navigator_name} te puede ayudar a aplicar: "
            "{navigator_phone}."
        ),
    },
    "nudge_deadline": {
        "en": " Deadline: {date}.",
        "es": " Fecha límite: {date}.",
    },
    "nudge_skip": {
        "en": "OK, skipped. I'll only text you about things that fit what you asked for.",
        "es": "OK, saltado. Solo te escribiré sobre cosas que encajen con lo que pediste.",
    },
}


def t(key: str, lang: str, **kwargs) -> str | list[str]:
    entry = COPY[key]
    value = entry.get(lang) or entry["en"]
    if isinstance(value, list):
        return [v.format(**kwargs) for v in value]
    return value.format(**kwargs)

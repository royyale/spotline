"""All user-facing SMS copy, English and Spanish, about a 5th-grade reading level.

Keep each message under 320 characters (two SMS segments). tests/test_i18n.py enforces it.
Placeholders use str.format. A value may be a list to send several texts in a row.
"""

COPY: dict[str, dict[str, str | list[str]]] = {
    "welcome_hi": {
        "en": (
            "Hi! I'm Spotline, an AI helper your shelter partners with. I can watch your benefit "
            "renewal dates, explain confusing letters, and point you to good stuff for your "
            "family. Reply YES to start (or SÍ para español). Text STOP anytime to end."
        ),
        "es": (
            "Hi! I'm Spotline, an AI helper your shelter partners with. I can watch your benefit "
            "renewal dates, explain confusing letters, and point you to good stuff for your "
            "family. Reply YES to start (or SÍ para español). Text STOP anytime to end."
        ),
    },
    "welcome_invited": {
        "en": (
            "Hi {name}! I'm Spotline, an AI helper that works with {org}. {referrer} asked me to "
            "reach out. I can watch your benefit renewal dates, explain confusing letters, and "
            "point you to good stuff for your family. Reply YES to start (or SÍ para español). "
            "Text STOP anytime."
        ),
        "es": (
            "Hi {name}! I'm Spotline, an AI helper that works with {org}. {referrer} asked me to "
            "reach out. I can watch your benefit renewal dates, explain confusing letters, and "
            "point you to good stuff for your family. Reply YES to start (or SÍ para español). "
            "Text STOP anytime."
        ),
    },
    "consent_retry": {
        "en": (
            "No rush, and I'm here when you are. Reply YES to start (or SÍ para español). "
            "Text STOP anytime to end."
        ),
        "es": (
            "Sin prisa, aquí estoy. Responde SÍ para empezar. Escribe STOP cuando quieras "
            "para terminar."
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
    "ask_age_band_retry": {
        "en": "Please reply with a number from 1 to 5.",
        "es": "Responde con un número del 1 al 5.",
    },
    "menu": {
        "en": (
            "What would help most right now?\n1 Keep my food or health benefits\n2 Explain a "
            "letter I got\n3 Find something for my kids\n4 Explore what's out there for my "
            "family\nOr just tell me. HUMAN reaches a person anytime."
        ),
        "es": (
            "¿Qué te ayudaría más ahora?\n1 Mantener mis beneficios de comida o salud\n2 "
            "Explicar una carta que recibí\n3 Encontrar algo para mis hijos\n4 Explorar qué hay "
            "para mi familia\nO solo dímelo. PERSONA te comunica con alguien."
        ),
    },
    "menu_main": {
        "en": (
            "You're in. 💛 What would help most right now: keeping your food or health benefits "
            "on track, a letter you got, something for your kids, or seeing what's out there for "
            "your family? Just tell me in your own words."
        ),
        "es": (
            "Listo. 💛 ¿Qué te ayudaría más ahora?\n1 Mantener mis beneficios de comida o "
            "salud\n2 Explicar una carta que recibí\n3 Encontrar algo para mis hijos\n4 "
            "Explorar qué hay para mi familia\nO solo dímelo."
        ),
    },
    "menu_again": {
        "en": "Reply 1, 2, 3 or 4, or tell me in your own words what you need.",
        "es": "Responde 1, 2, 3 o 4, o dime con tus palabras qué necesitas.",
    },
    "warm_close": {
        "en": (
            "That's it for now. Anything else on your mind this week? Text me anytime, and HUMAN "
            "reaches {navigator_name}, a real person on our team."
        ),
        "es": (
            "Eso es todo por ahora. ¿Algo más esta semana? Escríbeme cuando quieras, y PERSONA "
            "te comunica con {navigator_name}, una persona real de nuestro equipo."
        ),
    },
    "name_thanks": {
        "en": "Nice to meet you, {name}. 💛",
        "es": "Mucho gusto, {name}. 💛",
    },
    "explore_menu": {
        "en": "What are you looking for? Reply a number:\n{needs}\nOr just tell me.",
        "es": "¿Qué buscas? Responde un número:\n{needs}\nO solo dímelo.",
    },
    "explore_nothing_yet": {
        "en": (
            "I don't have anything for {need} that fits yet. I'll remember you're looking and "
            "text you when something does."
        ),
        "es": (
            "Todavía no tengo nada de {need} que encaje. Recordaré que lo buscas y te escribiré "
            "cuando haya algo."
        ),
    },
    "work_rule_subject": {
        "en": (
            "Heads up: with no child 13 or under at home, {program} asks for {hours} hours a "
            "month of work or volunteering, unless an exception fits you (pregnant, a disability, "
            "or without a home for a long time). I can track hours. Text HOURS, or HUMAN if you "
            "think an exception fits. {disclaimer}"
        ),
        "es": (
            "Aviso: sin un hijo de 13 años o menos en casa, {program} pide {hours} horas al mes "
            "de trabajo o voluntariado, a menos que tengas una excepción (embarazo, discapacidad, "
            "o mucho tiempo sin vivienda). Puedo anotar horas. Escribe HORAS, o PERSONA si crees "
            "que una excepción te aplica. {disclaimer}"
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
            "Whether the {program} work rule applies to you depends on how your {program} is set "
            "up, and I'm not sure. I'm an AI, so {navigator_name}, a real person, will check and "
            "text you. {disclaimer}"
        ),
        "es": (
            "Si la regla de trabajo de {program} aplica para ti depende de cómo está armado tu "
            "{program}, y no estoy segura. Soy una IA, así que {navigator_name}, una persona "
            "real, lo revisará y te escribirá. {disclaimer}"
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
            "Spotline help. I'm an AI helper. Text MENU for what I can do, HUMAN to reach "
            "{navigator_name} ({navigator_phone}), WHAT DO YOU KNOW to see what I remember, STOP "
            "to end, DELETE to erase everything."
        ),
        "es": (
            "Ayuda de Spotline. Soy una IA. Escribe MENU para ver qué hago, PERSONA para hablar "
            "con {navigator_name} ({navigator_phone}), QUE SABES para ver lo que recuerdo, STOP "
            "para terminar, BORRAR para borrar todo."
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
        "en": "I didn't quite catch that. Text MENU to see what I can do, or HUMAN for a person.",
        "es": (
            "No entendí bien. Escribe MENU para ver qué puedo hacer, o PERSONA para hablar con "
            "alguien."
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
            "I'm an AI, so for this one I'm bringing in {navigator_name}, a real person on our "
            "team. They'll text you soon. If you can't wait, call {navigator_phone}."
        ),
        "es": (
            "Soy una IA, así que para esto traigo a {navigator_name}, una persona real de nuestro "
            "equipo. Te escribirá pronto. Si no puedes esperar, llama al {navigator_phone}."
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
            "{name}, 1 week left for your {program} renewal, due {date}. Reply DONE if it's "
            "already in, or HUMAN if you'd like help with it. No rush either way."
        ),
        "es": (
            "{name}, falta 1 semana para tu renovación de {program}, vence el {date}. Responde "
            "LISTO si ya la hiciste, o PERSONA si quieres ayuda. Sin prisa."
        ),
    },
    "reminder_t2": {
        "en": (
            "{name}, 2 days left: your {program} renewal is due {date}. Want help with it today? "
            "{navigator_name} is at {navigator_phone}. Reply DONE if it's already in."
        ),
        "es": (
            "{name}, faltan 2 días: tu renovación de {program} vence el {date}. ¿Quieres ayuda "
            "hoy? {navigator_name} está en {navigator_phone}. Responde LISTO si ya la hiciste."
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
        "en": (
            "{site} confirmed your {hours} hours. {verified} of {required} confirmed this month. 💛"
        ),
        "es": (
            "{site} confirmó tus {hours} horas. {verified} de {required} confirmadas este mes. 💛"
        ),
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
        "en": "Hi{name}! Send me a photo of a letter, or just tell me what you need.",
        "es": "¡Hola{name}! Mándame una foto de una carta, o dime qué necesitas.",
    },
    "intent_confirm": {
        "en": "Sounds like you might want to {action}. Say YES and I'll do that, or tell me more.",
        "es": "Parece que quieres {action}. Responde SÍ para eso, o cuéntame más.",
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
    "intent_label_start_program": {"en": "get started on that", "es": "empezar con eso"},
    "intent_label_explore": {"en": "see what's out there", "es": "ver qué hay"},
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
            "Since it depends on your situation, I also sent this to {navigator_name} to "
            "double-check."
        ),
        "es": (
            "Como depende de tu situación, también se lo envié a {navigator_name} para revisarlo."
        ),
    },
    "navigator_reply": {
        "en": "From {navigator_name}: {message}",
        "es": "De {navigator_name}: {message}",
    },
    "nudge": {
        "en": (
            "{name}something that might fit you: {title}. {description} Reply YES for how to "
            "start, or NO to skip."
        ),
        "es": (
            "{name}algo que puede servirte: {title}. {description} Responde YES para saber cómo "
            "empezar, o NO para saltar."
        ),
    },
    "spotted": {
        "en": (
            "{name}spotted for you this month: {title}. {description} Reply YES for how to "
            "start, or NO to skip."
        ),
        "es": (
            "{name}visto para ti este mes: {title}. {description} Responde YES para saber cómo "
            "empezar, o NO para saltar."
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
    "crisis_self_harm": {
        "en": (
            "I'm really glad you told me. You matter. If you're thinking about hurting yourself, "
            "please call or text 988 right now (free, 24/7). I'm an AI, so I'm also asking "
            "{navigator_name}, a real person on our team, to reach you today."
        ),
        "es": (
            "Me alegra que me lo dijeras. Tú importas. Si piensas en hacerte daño, llama o envía "
            "un texto al 988 ahora (gratis, 24/7, en español). Soy una IA, así que también le pido "
            "a {navigator_name}, una persona real de nuestro equipo, que te contacte hoy."
        ),
    },
    "crisis_dv": {
        "en": (
            "I'm so sorry. You don't deserve that, and it's not your fault. The National DV "
            "Hotline is 1-800-799-7233 (or text START to 88788), any time. If you're in danger "
            "now, call 911. I'm an AI, so I'm also asking {navigator_name} to reach you today."
        ),
        "es": (
            "Lo siento mucho. No mereces eso y no es tu culpa. La Línea Nacional contra la "
            "Violencia Doméstica: 1-800-799-7233 (en español), a cualquier hora. Si estás en "
            "peligro ahora, llama al 911. Soy una IA; también le pido a {navigator_name} que te "
            "contacte hoy."
        ),
    },
    "crisis_child": {
        "en": (
            "Thank you for telling me. If a child is in danger right now, call 911. For help "
            "keeping a child safe in Illinois, the DCFS line is 1-800-252-2873, 24/7. I'm an AI, "
            "so I'm asking {navigator_name}, a real person, to reach you today."
        ),
        "es": (
            "Gracias por decírmelo. Si un niño está en peligro ahora, llama al 911. Para ayuda en "
            "Illinois, la línea de DCFS es 1-800-252-2873, 24/7. Soy una IA, así que le pido a "
            "{navigator_name}, una persona real, que te contacte hoy."
        ),
    },
    "crisis_danger": {
        "en": (
            "I'm here. If you're in danger right now, please call 911. If you're safe for the "
            "moment, tell me a little more and I'll get {navigator_name}, a real person on our "
            "team, to reach you today. I'm an AI, and this one needs a person."
        ),
        "es": (
            "Estoy aquí. Si estás en peligro ahora, llama al 911. Si estás a salvo por ahora, "
            "cuéntame un poco más y haré que {navigator_name}, una persona real de nuestro "
            "equipo, te contacte hoy. Soy una IA y esto necesita una persona."
        ),
    },
    "crisis_medical": {
        "en": (
            "Please call 911 right now if someone can't breathe, is unconscious, or is bleeding "
            "badly. I'm an AI, and I'm asking {navigator_name} to check on you today."
        ),
        "es": (
            "Llama al 911 ahora mismo si alguien no puede respirar, está inconsciente o sangra "
            "mucho. Soy una IA, y le pido a {navigator_name} que te contacte hoy."
        ),
    },
    "remembered": {
        "en": "Got it, I'll remember {label}: {value}. 💛 Reply NO if that's not right.",
        "es": "Listo, recordaré {label}: {value}. 💛 Responde NO si no es correcto.",
    },
    "what_do_you_know_intro": {
        "en": "Here's everything I've got about you:\n{lines}\nText FORGET to remove any of it.",
        "es": "Esto es todo lo que tengo sobre ti:\n{lines}\nEscribe OLVIDAR para quitar algo.",
    },
    "what_do_you_know_nothing": {
        "en": "I don't have anything stored about you yet besides your phone number.",
        "es": "Todavía no tengo nada guardado sobre ti aparte de tu número de teléfono.",
    },
    "forget_prompt": {
        "en": "What should I forget? Reply a number:\n{lines}\n0 Never mind",
        "es": "¿Qué quieres que olvide? Responde un número:\n{lines}\n0 Nada",
    },
    "forget_done": {
        "en": "Done. I no longer have {label}.",
        "es": "Listo. Ya no tengo {label}.",
    },
    "q_name": {
        "en": (
            "What should I call you? It just makes my texts friendlier. (Totally fine to say skip.)"
        ),
        "es": "¿Cómo te llamo? Solo hace mis textos más amigables. (Puedes decir saltar.)",
    },
    "q_kids_ages": {
        "en": (
            "Mind telling me your kids' ages? It helps me find programs that fit them. (Totally "
            "fine to say skip.)"
        ),
        "es": (
            "¿Me dices las edades de tus hijos? Me ayuda a encontrar programas que les queden. "
            "(Puedes decir saltar.)"
        ),
    },
    "q_youngest": {
        "en": (
            "Mind telling me how old your youngest is? It tells me whether the new work rules "
            "apply to you. (Totally fine to say skip.)"
        ),
        "es": (
            "¿Me dices la edad de tu hijo menor? Me dice si las nuevas reglas de trabajo aplican "
            "para ti. (Puedes decir saltar.)"
        ),
    },
    "q_neighborhood": {
        "en": (
            "What part of Chicago are you in these days? Just the neighborhood, so I can find "
            "things close by. (Totally fine to say skip.)"
        ),
        "es": (
            "¿En qué parte de Chicago estás ahora? Solo el barrio, para buscar cosas cerca. "
            "(Puedes decir saltar.)"
        ),
    },
    "q_program": {
        "en": (
            "Which one should I watch first? 1 SNAP (food) 2 Medicaid (health) 3 WIC 4 TANF "
            "5 CCAP (child care), or just tell me."
        ),
        "es": (
            "¿Cuál vigilo primero? 1 SNAP (comida) 2 Medicaid (salud) 3 WIC 4 TANF 5 CCAP "
            "(cuidado de niños), o solo dímelo."
        ),
    },
    "q_renewal_date": {
        "en": (
            "Do you know when your {program} renews? Reply a date like 11/15, or snap a photo of "
            "any letter about it and I'll find the date. (Skip is fine too.)"
        ),
        "es": (
            "¿Sabes cuándo se renueva tu {program}? Responde una fecha como 11/15, o manda foto "
            "de cualquier carta y yo encuentro la fecha. (También puedes saltar.)"
        ),
    },
    "skipped_ok": {
        "en": "No problem. I'm here when you're ready.",
        "es": "No hay problema. Aquí estoy cuando quieras.",
    },
    "celebrate_date_set": {
        "en": (
            "Done: your {program} renewal is {date}. I'll text you 30, 14, 7 and 2 days before so "
            "nothing sneaks up on you. 🎉"
        ),
        "es": (
            "Listo: tu renovación de {program} es el {date}. Te escribiré 30, 14, 7 y 2 días "
            "antes para que nada te tome por sorpresa. 🎉"
        ),
    },
    "celebrate_hours_goal": {
        "en": "You hit {required} confirmed hours this month. That's the whole requirement. 🎉",
        "es": "Llegaste a {required} horas confirmadas este mes. Es todo el requisito. 🎉",
    },
    "celebrate_renewal_done": {
        "en": (
            "Your {program} is renewed. That's a big one. 🎉 Do you know the new renewal date? "
            "Reply it, snap the letter, or skip."
        ),
        "es": (
            "Tu {program} está renovado. Eso es grande. 🎉 ¿Sabes la nueva fecha? Respóndela, "
            "manda foto de la carta, o salta."
        ),
    },
    "celebrate_approval": {
        "en": "That's an approval. 🎉 Nice work getting it done.",
        "es": "Es una aprobación. 🎉 Bien hecho.",
    },
    "renewal_done_which": {
        "en": "Which one got renewed?\n{lines}",
        "es": "¿Cuál se renovó?\n{lines}",
    },
    "explore_options": {
        "en": "{need}, here's what I've got:\n{lines}\nReply a number for details.{more}",
        "es": "{need}, esto es lo que tengo:\n{lines}\nResponde un número para ver más.{more}",
    },
    "explore_more_hint": {
        "en": " Or MORE for the next few.",
        "es": " O MAS para ver otros.",
    },
    "explore_more_none": {
        "en": (
            "That's everything I have for {need} right now. Text EXPLORE to look at another need."
        ),
        "es": (
            "Eso es todo lo que tengo de {need} por ahora. Escribe EXPLORAR para ver otra cosa."
        ),
    },
    "explore_card": {
        "en": (
            "Did you know? {title}\n{what}\nWho it's for: {who}\nCost: {cost}\nHow to start: "
            "{how}{deadline}"
        ),
        "es": (
            "¿Sabías? {title}\n{what}\nPara quién: {who}\nCosto: {cost}\nCómo empezar: "
            "{how}{deadline}"
        ),
    },
    "explore_card_actions": {
        "en": (
            "Reply START to begin and I'll check in on how it goes, CHECK to see if it fits you, "
            "or MORE for others."
        ),
        "es": (
            "Responde EMPEZAR para comenzar y te doy seguimiento, REVISAR para ver si te queda, "
            "o MAS para ver otros."
        ),
    },
    "saved_ok": {
        "en": "Saved: {title}. Text SAVED anytime to see your list.",
        "es": "Guardado: {title}. Escribe SAVED cuando quieras para ver tu lista.",
    },
    "saved_list": {
        "en": "Your saved list:\n{lines}\nReply a number for details.",
        "es": "Tu lista guardada:\n{lines}\nResponde un número para ver más.",
    },
    "saved_none": {
        "en": "Nothing saved yet. Text EXPLORE to look around.",
        "es": "Nada guardado todavía. Escribe EXPLORAR para ver qué hay.",
    },
    "fit_yes": {
        "en": (
            "This one might fit you: {title}. How to start: {how} Want me to ask them to reach "
            "out to you? Reply INTRO, or NO for not now."
        ),
        "es": (
            "Este puede quedarte: {title}. Cómo empezar: {how} ¿Quieres que les pida que te "
            "contacten? Responde INTRO, o NO por ahora."
        ),
    },
    "fit_no": {
        "en": "{title} doesn't fit right now: {reason}. Text MORE to see others.",
        "es": "{title} no te queda por ahora: {reason}. Escribe MAS para ver otros.",
    },
    "fit_unknown": {
        "en": (
            "I can't tell from what I know. I'm an AI, so I'll ask {navigator_name} to check "
            "{title} with you."
        ),
        "es": (
            "No puedo saberlo con lo que sé. Soy una IA, así que le pediré a {navigator_name} "
            "que revise {title} contigo."
        ),
    },
    "what_is_program": {
        "en": "{program}: {how} Questions: {phone}. {disclaimer}",
        "es": "{program}: {how} Preguntas: {phone}. {disclaimer}",
    },
    "what_is_term": {
        "en": "{term}: {definition}",
        "es": "{term}: {definition}",
    },
    "intro_requested": {
        "en": (
            "Asked. I've let {navigator_name} know you'd like {title} to reach out. They'll "
            "confirm with the program first, then you'll hear from them."
        ),
        "es": (
            "Listo. Le avisé a {navigator_name} que quieres que {title} te contacte. Primero lo "
            "confirmará con el programa, y luego te escribirán."
        ),
    },
    "intro_recent": {
        "en": "I already asked about {title} recently. I'll let you know as soon as they answer.",
        "es": "Ya pregunté sobre {title} hace poco. Te aviso en cuanto respondan.",
    },
    "intro_connected": {
        "en": "Good news: {title} said yes and is expecting you. {how} 💛",
        "es": "Buena noticia: {title} dijo que sí y te espera. {how} 💛",
    },
    "intro_not_now": {
        "en": "{title} can't take new families right now. I'll keep looking for you.",
        "es": "{title} no puede recibir familias nuevas por ahora. Seguiré buscando para ti.",
    },
    "intro_declined": {
        "en": "No problem. I won't bring it up again for a while.",
        "es": "No hay problema. No lo mencionaré por un tiempo.",
    },
    "web_eyebrow": {"en": "Chicago · free · by text", "es": "Chicago · gratis · por texto"},
    "web_headline": {
        "en": "A text line that moves with your family.",
        "es": "Una línea de texto que se mueve con tu familia.",
    },
    "web_sub": {
        "en": (
            "Spotline watches your SNAP and Medicaid dates, explains confusing letters, and "
            "finds good things for your kids. No app. No forms. Just texts, in English or "
            "Spanish."
        ),
        "es": (
            "Spotline vigila tus fechas de SNAP y Medicaid, explica cartas confusas y encuentra "
            "cosas buenas para tus hijos. Sin app. Sin formularios. Solo textos, en español o "
            "inglés."
        ),
    },
    "web_phone_label": {"en": "Your phone number", "es": "Tu número de teléfono"},
    "web_cta": {"en": "Start", "es": "Empezar"},
    "web_phone_error": {
        "en": "That number didn't look right. Try 10 digits, like 312 555 0123.",
        "es": "Ese número no se ve bien. Prueba 10 dígitos, como 312 555 0123.",
    },
    "web_consent": {
        "en": (
            "Texting starts when Spotline launches at your shelter or school. Until then you can "
            "chat right here. By tapping Start you agree Spotline may text you at launch, a few "
            "texts a week at most. Message rates may apply. Text STOP anytime to end."
        ),
        "es": (
            "Los textos empiezan cuando Spotline se lance en tu refugio o escuela. Mientras "
            "tanto puedes chatear aquí. Al tocar Empezar aceptas que Spotline te escriba al "
            "lanzar, unos pocos textos por semana. Pueden aplicar tarifas. Escribe STOP cuando "
            "quieras."
        ),
    },
    "web_try_link": {
        "en": "Or try it right here, no number needed",
        "es": "O pruébalo aquí mismo, sin número",
    },
    "web_f1_title": {"en": "Nothing sneaks up on you", "es": "Nada te toma por sorpresa"},
    "web_f1": {
        "en": "Tell it when SNAP or Medicaid renews and it texts you 30, 14, 7 and 2 days before.",
        "es": "Dile cuándo se renueva SNAP o Medicaid y te escribe 30, 14, 7 y 2 días antes.",
    },
    "web_f2_title": {"en": "Letters, explained", "es": "Cartas, explicadas"},
    "web_f2": {
        "en": (
            "Snap a photo of any notice and get back what it means and what to do, in plain words."
        ),
        "es": (
            "Toma foto de cualquier aviso y recibe qué significa y qué hacer, en palabras simples."
        ),
    },
    "web_f3_title": {"en": "A real person when it counts", "es": "Una persona real cuando importa"},
    "web_f3": {
        "en": (
            "It's an AI helper, and it says so. When something is unclear, a navigator on our "
            "team steps in."
        ),
        "es": (
            "Es una IA, y lo dice. Cuando algo no está claro, un navegador de nuestro equipo "
            "interviene."
        ),
    },
    "web_footer": {
        "en": (
            "Spotline works with Chicago shelters and schools. Your case manager can add you too. "
            "We never ask for a Social Security number, and you can text DELETE to erase "
            "everything, anytime."
        ),
        "es": (
            "Spotline trabaja con refugios y escuelas de Chicago. Tu trabajador social también "
            "puede agregarte. Nunca pedimos número de Seguro Social, y puedes escribir BORRAR "
            "para borrar todo, cuando quieras."
        ),
    },
    # Landing page (Oct 19 redesign: the letter and the text). Every string here is seen by judges,
    # partners and parents; keep VOICE.md words and the two-line headline budget (about 32 chars).
    "web_headline2": {"en": "Benefits assume a mailbox.", "es": "Los beneficios suponen un buzón."},
    "web_sub2": {
        "en": (
            "Spotline turns the one thing a family keeps, a phone number, into theirs. Free, in "
            "Chicago, in English or Spanish."
        ),
        "es": (
            "Spotline convierte lo único que una familia conserva, su número de teléfono, en su "
            "buzón. Gratis, en Chicago, en español o inglés."
        ),
    },
    "web_pick_letter": {"en": "Pick a letter", "es": "Elige una carta"},
    "web_pick_hint": {
        "en": "Five sample letters. Spotline's reply is word for word what it texts back.",
        "es": "Cinco cartas de muestra. La respuesta es palabra por palabra lo que Spotline envía.",
    },
    "web_letter_snap_renewal": {"en": "SNAP renewal", "es": "Renovación de SNAP"},
    "web_letter_medicaid_renewal": {"en": "Medicaid renewal", "es": "Renovación de Medicaid"},
    "web_letter_snap_request_for_info": {
        "en": "Request for documents",
        "es": "Solicitud de documentos",
    },
    "web_letter_snap_termination": {"en": "Benefits ending", "es": "Beneficios que terminan"},
    "web_letter_blurry_partial": {"en": "A blurry photo", "es": "Una foto borrosa"},
    "landing_letter_alt": {
        "en": "A sample {label} letter from Illinois, the kind a family photographs",
        "es": "Una carta de muestra de Illinois, {label}, como las que una familia fotografía",
    },
    "web_thread_you": {"en": "You", "es": "Tú"},
    "web_thread_photo": {"en": "Photo of the letter", "es": "Foto de la carta"},
    "web_thread_time": {"en": "Just now", "es": "Ahora"},
    # Section: the address changes
    "web_p_title": {
        "en": "The address changes. The number doesn't.",
        "es": "La dirección cambia. El número no.",
    },
    "web_p_body": {
        "en": (
            "Every benefits program in America still assumes you have a mailbox. Renewals and "
            "requests for documents go to an address the family has already left. Miss one, and "
            "benefits stop, even for a family that still qualifies."
        ),
        "es": (
            "Cada programa de beneficios en Estados Unidos todavía supone que tienes un buzón. Las "
            "renovaciones y solicitudes de documentos llegan a una dirección que la familia ya "
            "dejó. Si se pierde una, los beneficios paran, aunque la familia todavía califique."
        ),
    },
    "web_stat1_n": {"en": "22,000", "es": "22,000"},
    "web_stat1": {
        "en": (
            "Chicago Public Schools students lived without a stable home in the 2024–25 school "
            "year."
        ),
        "es": (
            "estudiantes de las Escuelas Públicas de Chicago vivieron sin un hogar estable en el "
            "año escolar 2024–25."
        ),
    },
    "web_stat1_src": {
        "en": "Chicago Coalition to End Homelessness, 2026",
        "es": "Chicago Coalition to End Homelessness, 2026",
    },
    "web_stat2_n": {"en": "16%", "es": "16%"},
    "web_stat2": {
        "en": "fewer people in Illinois on SNAP than a year earlier, after the new federal rules.",
        "es": (
            "menos personas en Illinois con SNAP que un año antes, tras las nuevas reglas "
            "federales."
        ),
    },
    "web_stat2_src": {
        "en": "Illinois Department of Human Services, June 2026",
        "es": "Departamento de Servicios Humanos de Illinois, junio de 2026",
    },
    "web_map_alt": {
        "en": "Daniel Burnham's 1909 map of Chicago, the city's grid growing outward from the lake",
        "es": (
            "El mapa de Chicago de Daniel Burnham de 1909, la cuadrícula de la ciudad creciendo "
            "desde el lago"
        ),
    },
    # Section: the first week, printed as a slip
    "web_w_title": {"en": "The first week", "es": "La primera semana"},
    "web_w_body": {
        "en": (
            "No form and no sign-up. Help first, one question at a time, always with a why and "
            "a skip. This is the whole first week, as it happens in texts."
        ),
        "es": (
            "Sin formulario y sin registro. Primero la ayuda, una pregunta a la vez, siempre con "
            "un porqué y la opción de saltarla. Esta es toda la primera semana, en textos."
        ),
    },
    "web_w_g1": {"en": "Day one", "es": "Día uno"},
    "web_w_r1": {
        "en": "Spotline texts hello and asks what would help most",
        "es": "Spotline saluda y pregunta qué ayudaría más",
    },
    "web_w_r1v": {"en": "1 text", "es": "1 texto"},
    "web_w_r2": {
        "en": "You answer: SNAP, it renews 11/15",
        "es": "Respondes: SNAP, se renueva el 15/11",
    },
    "web_w_r2v": {"en": "1 text", "es": "1 texto"},
    "web_w_r3": {
        "en": "Reminders set for 30, 14, 7 and 2 days before",
        "es": "Recordatorios para 30, 14, 7 y 2 días antes",
    },
    "web_w_r3v": {"en": "under a minute", "es": "menos de un minuto"},
    "web_w_g2": {"en": "Any day", "es": "Cualquier día"},
    "web_w_r4": {
        "en": "A photo of any letter from the state",
        "es": "Una foto de cualquier carta del estado",
    },
    "web_w_r4v": {"en": "1 photo", "es": "1 foto"},
    "web_w_r5": {
        "en": "What it means, the deadline and the number to call",
        "es": "Qué significa, la fecha límite y el número al que llamar",
    },
    "web_w_r5v": {"en": "seconds", "es": "segundos"},
    "web_w_g3": {"en": "When it's unclear", "es": "Cuando no está claro"},
    "web_w_r6": {
        "en": "Bryson, a real person on our team, texts you",
        "es": "Bryson, una persona real de nuestro equipo, te escribe",
    },
    "web_w_r6v": {"en": "same day", "es": "el mismo día"},
    "web_w_total": {
        "en": "What you hold at the end: your SNAP, renewed.",
        "es": "Lo que tienes al final: tu SNAP, renovado.",
    },
    # Section: who it's for (split, tabs)
    "web_f_title": {
        "en": "For shelters, schools and health plans",
        "es": "Para refugios, escuelas y planes de salud",
    },
    "web_f_tab1": {"en": "Shelters", "es": "Refugios"},
    "web_f_tab2": {"en": "Schools", "es": "Escuelas"},
    "web_f_tab3": {"en": "Health plans", "es": "Planes de salud"},
    "web_f_h1": {"en": "Add a family in one text", "es": "Agrega a una familia en un texto"},
    "web_f_b1": {
        "en": (
            "A case manager enters a first name and a number. Spotline says hello, and the family "
            "decides. Nothing else happens until they reply YES."
        ),
        "es": (
            "Un trabajador social escribe un nombre y un número. Spotline saluda, y la familia "
            "decide. No pasa nada más hasta que responden SÍ."
        ),
    },
    "web_f_h2": {"en": "The student who moved again", "es": "El estudiante que se mudó otra vez"},
    "web_f_b2": {
        "en": (
            "When a family moves, the number moves with them. Spotline keeps the dates and the "
            "letters, so the school keeps the child."
        ),
        "es": (
            "Cuando una familia se muda, el número se muda con ella. Spotline guarda las fechas y "
            "las cartas, y la escuela conserva al niño."
        ),
    },
    "web_f_h3": {"en": "Families never pay", "es": "Las familias nunca pagan"},
    "web_f_b3": {
        "en": (
            "Health plans and hospitals do, because every family that loses Medicaid over "
            "paperwork costs them money."
        ),
        "es": (
            "Pagan los planes de salud y los hospitales, porque cada familia que pierde Medicaid "
            "por papeleo les cuesta dinero."
        ),
    },
    "web_f_act1": {"en": "Text me", "es": "Escríbeme"},
    "web_f_act2": {"en": "See the demo", "es": "Ver la demo"},
    "web_rookery_alt": {
        "en": (
            "Burnham and Root's 1886 elevation drawing of the Rookery Building on LaSalle Street, "
            "in clay and cream"
        ),
        "es": (
            "Dibujo de 1886 de Burnham y Root de la fachada del edificio Rookery en LaSalle "
            "Street, en arcilla y crema"
        ),
    },
    # Section: the card of what we never ask
    "web_n_title": {"en": "What Spotline never asks", "es": "Lo que Spotline nunca pide"},
    "web_n_items": {
        "en": (
            "No Social Security number|No immigration status|No address|No proof of anything|"
            "WHAT DO YOU KNOW shows everything it remembers|DELETE erases it all"
        ),
        "es": (
            "Sin número de Seguro Social|Sin estatus migratorio|Sin dirección|Sin pruebas de nada|"
            "QUÉ SABES DE MÍ muestra todo lo que recuerda|BORRAR lo elimina todo"
        ),
    },
    "web_n_foot": {
        "en": "It's an AI helper, and it says so in its first text.",
        "es": "Es una IA, y lo dice en su primer texto.",
    },
    "web_mailbox_alt": {
        "en": "The embossed door of a U.S. mailbox",
        "es": "La puerta grabada de un buzón de correo de EE. UU.",
    },
    # Section: the reply card
    "web_c_lead": {
        "en": (
            "There's no app and no form. A parent, or a case manager, enters a number. That's the "
            "door."
        ),
        "es": (
            "No hay app ni formulario. Un padre o madre, o un trabajador social, escribe un "
            "número. Esa es la puerta."
        ),
    },
    "web_c_title": {"en": "Start with one letter.", "es": "Empieza con una carta."},
    "web_c_body": {"en": "Or a date. Or just hello.", "es": "O una fecha. O solo un hola."},
    "web_consent_short": {
        "en": (
            "By tapping Start you agree Spotline may text you at launch, a few texts a week at "
            "most. Text STOP anytime."
        ),
        "es": (
            "Al tocar Empezar aceptas que Spotline te escriba al lanzar, unos pocos textos por "
            "semana. Escribe STOP cuando quieras."
        ),
    },
    # Footer: the back of the card
    "web_sign": {"en": "Spotline, Chicago", "es": "Spotline, Chicago"},
    "web_link_try": {"en": "Try it in the browser", "es": "Pruébalo en el navegador"},
    "web_link_staff": {"en": "For shelter staff", "es": "Para el personal del refugio"},
    "web_link_lang": {"en": "En español", "es": "In English"},
    "web_stamp_alt": {
        "en": "A Chicago street in July 1941",
        "es": "Una calle de Chicago en julio de 1941",
    },
    "web_credits": {
        "en": (
            "Pictures: Plan of Chicago, Burnham, 1909; Rookery Building, Burnham and Root, 1886; "
            "State and Washington Streets, Varin, 1928, Art Institute of Chicago, CC0. U.S. Mail "
            "Box, Khrystinasnell, CC0. Chicago street, 1941, polkbritton, public domain. Sample "
            "letters are not real."
        ),
        "es": (
            "Imágenes: Plan of Chicago, Burnham, 1909; Rookery Building, Burnham y Root, 1886; "
            "State and Washington Streets, Varin, 1928, Art Institute of Chicago, CC0. U.S. Mail "
            "Box, Khrystinasnell, CC0. Calle de Chicago, 1941, polkbritton, dominio público. Las "
            "cartas de muestra no son reales."
        ),
    },
    "web_text_hi": {"en": "Text HI to", "es": "Escribe HOLA al"},
    "web_text_consent": {
        "en": (
            "Texting HI opts you in. A few texts a week at most. Message rates may apply. "
            "Text STOP anytime to end."
        ),
        "es": (
            "Al escribir HOLA aceptas recibir textos. Unos pocos por semana. Pueden aplicar "
            "tarifas. Escribe STOP cuando quieras."
        ),
    },
    "web_no_phone": {
        "en": "No phone handy? Chat right here instead.",
        "es": "¿Sin teléfono a la mano? Chatea aquí.",
    },
    "web_try_hint": {
        "en": "You're texting Spotline. Reply like you would in Messages.",
        "es": "Estás escribiéndole a Spotline. Responde como en Mensajes.",
    },
    "web_leave": {"en": "Start over", "es": "Empezar de nuevo"},
    "web_compose": {"en": "Text Spotline…", "es": "Escríbele a Spotline…"},
    "web_send": {"en": "Send", "es": "Enviar"},
    "web_typing": {"en": "Spotline is typing…", "es": "Spotline está escribiendo…"},
    "web_photo_label": {"en": "Send a sample letter", "es": "Enviar una carta de muestra"},
    "web_photo_send": {"en": "Send photo", "es": "Enviar foto"},
    # --- Journeys: the way in, then check-ins until it's done ---
    "journey_card": {
        "en": "{title}\n{what}\nTo start: {how}",
        "es": "{title}\n{what}\nPara empezar: {how}",
    },
    "journey_card_program": {
        "en": "{title}\nTo start: {how}",
        "es": "{title}\nPara empezar: {how}",
    },
    "journey_program_how": {
        "en": (
            "apply online at {url}, or call {phone}. Your local IDHS office can help in person too."
        ),
        "es": (
            "solicita en línea en {url}, o llama al {phone}. Tu oficina local de IDHS también "
            "puede ayudarte en persona."
        ),
    },
    "journey_offer": {
        "en": (
            "Want me to keep track of this one? I'll check in in a few days to see how it went. "
            "Reply YES, or NO if not now."
        ),
        "es": (
            "¿Quieres que le dé seguimiento? Te escribo en unos días para ver cómo te fue. "
            "Responde SÍ, o NO si ahora no."
        ),
    },
    "journey_started": {
        "en": (
            "Got it, I'm keeping track of {title}. I'll check in on {date}. Reply DONE whenever "
            "it's in, or STUCK if something gets in the way. 💛"
        ),
        "es": (
            "Listo, le doy seguimiento a {title}. Te escribo el {date}. Responde LISTO cuando "
            "esté hecho, o ATASCADO si algo se complica. 💛"
        ),
    },
    "journey_already": {
        "en": "I'm already keeping track of {title}. Reply DONE when it's in, or STUCK for help.",
        "es": (
            "Ya le doy seguimiento a {title}. Responde LISTO cuando esté, o ATASCADO si "
            "necesitas ayuda."
        ),
    },
    "journey_declined": {
        "en": "No problem. It's here whenever you want it; just say the word.",
        "es": "No hay problema. Aquí está cuando lo quieras; solo dime.",
    },
    "journey_checkin": {
        "en": (
            "Checking in: did you get a chance to start {title}? Reply DONE if it's in, STUCK if "
            "something's in the way, or NOT YET and I'll check back."
        ),
        "es": (
            "Te escribo para saber: ¿pudiste empezar {title}? Responde LISTO si ya está, "
            "ATASCADO si algo se complica, o TODAVIA NO y vuelvo a preguntar."
        ),
    },
    "journey_done": {
        "en": "{title}: done. That's a real win. 🎉 I'll stop checking in on it.",
        "es": "{title}: hecho. Es un gran logro. 🎉 Ya no te preguntaré por esto.",
    },
    "journey_stuck": {
        "en": (
            "Okay. Here's the way in again: {how}\nAnd I'm bringing in {navigator_name}, a real "
            "person on our team, to help you get unstuck."
        ),
        "es": (
            "Está bien. Aquí está el camino otra vez: {how}\nY traigo a {navigator_name}, una "
            "persona real de nuestro equipo, para ayudarte a destrabarlo."
        ),
    },
    "journey_not_yet": {
        "en": "No rush. I'll check back in a week. Reply DONE whenever it's in.",
        "es": "Sin prisa. Vuelvo a preguntar en una semana. Responde LISTO cuando esté.",
    },
    "journey_none_found": {
        "en": (
            "I don't have that one on my list yet, so I'm asking {navigator_name}, a real person "
            "on our team, to find the way in and text you."
        ),
        "es": (
            "Todavía no tengo eso en mi lista, así que le pido a {navigator_name}, una persona "
            "real de nuestro equipo, que encuentre el camino y te escriba."
        ),
    },
    "journey_start_what": {
        "en": "What would you like to start? Tell me the program or the thing you saw.",
        "es": "¿Qué quieres empezar? Dime el programa o lo que viste.",
    },
    "journey_line": {
        "en": "{title}: started {date}{next}",
        "es": "{title}: empezaste {date}{next}",
    },
    "journey_line_next": {
        "en": ", I'll check in {next}",
        "es": ", te escribo el {next}",
    },
    "web_photo": {"en": "Photo", "es": "Foto"},
    "web_photo_pick": {"en": "Choose a photo", "es": "Elegir una foto"},
    "web_person": {"en": "Get a person", "es": "Hablar con una persona"},
    "web_more": {"en": "More", "es": "Más"},
    "web_know": {"en": "What do you know about me?", "es": "¿Qué sabes de mí?"},
    "web_stop": {"en": "Stop texts", "es": "Parar los textos"},
}


def t(key: str, lang: str, **kwargs) -> str | list[str]:
    entry = COPY[key]
    value = entry.get(lang) or entry["en"]
    if isinstance(value, list):
        return [v.format(**kwargs) for v in value]
    return value.format(**kwargs)

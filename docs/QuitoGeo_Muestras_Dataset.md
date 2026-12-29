# Muestras del dataset sintético QuitoGeo (seed 42)

> Los códigos de nomenclatura son sintéticos. 6 ejemplos por nivel de dificultad.


## Nivel 1

| # | Texto sucio (entrada) | Dirección normalizada (respuesta) | Ruidos |
|---|---|---|---|
| 1 | `Ofelia, Av. Diego de Vásconez Oe3-24 e Av. La Prensa, UIO` | Av. Diego de Vásconez Oe3-24 y Av. La Prensa, Ofelia, Quito | reordenar |
| 2 | `y Av. Naciones Unidas, El Inca, Av. Amazonas 6394` | Av. Amazonas 6394 y Av. Naciones Unidas, El Inca, Quito | reordenar |
| 3 | `Av. Eloy Alfaro # 6048 Av. Carlos V, La Floresta` | Av. Eloy Alfaro 6048 y Av. Carlos V, La Floresta, Quito | quitar_conector |
| 4 | `Av. Real Audiencia # 4386 y Calle Machala Norte La Floresta` | Av. Real Audiencia 4386 y Calle Machala Norte, La Floresta, Quito | — |
| 5 | `Conjunto Habitacional El Bosque Bloque 11, Casa 19, Av. Mariscal Sucre N70-58 y Calle 25 de Mayo, Ponceano, Quito` | Av. Mariscal Sucre N70-58 y Calle 25 de Mayo, Conjunto Habitacional El Bosque, Bloque 11, Casa 19, Ponceano, Quito | reordenar |
| 6 | `Av. 12 de Octubre N23-92 esq. Calle Jorge Washington, Casa 31, Pisulí, Distrito Metropolitano de Quito` | Av. 12 de Octubre N23-92 y Calle Jorge Washington, Casa 31, Pisulí, Quito | — |

## Nivel 2

| # | Texto sucio (entrada) | Dirección normalizada (respuesta) | Ruidos |
|---|---|---|---|
| 1 | `Av. América, N66-74 / y , Av. Diego de Vásconez \| San Carlos, UIO..` | Av. América N66-74 y Av. Diego de Vásconez, San Carlos, Quito | puntuacion_caotica |
| 2 | `y Calle 25 de Mayo, La Carolina Av. Juan León Mera N20-33 entre calles Av. Patria` | Av. Juan León Mera N20-33 entre Av. Patria y Calle 25 de Mayo, La Carolina, Quito | reordenar |
| 3 | `av. mariscal scure nro. 5152 y calle bosmediano rumipamba` | Av. Mariscal Sucre 5152 y Calle Bosmediano, Rumipamba, Quito | typo, minusculas |
| 4 | `Av. 6 de Diciembre N47-86 entre la Av. El Inca y Calle Bosmediano, Monteserrín` | Av. 6 de Diciembre N47-86 entre Av. El Inca y Calle Bosmediano, Monteserrín, Quito | quitar_ciudad, quitar_conector |
| 5 | `av. eloy alfaro n35-119 esq. calle bosmediano, jaime roldos, dmq` | Av. Eloy Alfaro N35-119 y Calle Bosmediano, Jaime Roldós, Quito | minusculas, quitar_tildes |
| 6 | `Calle Principal N1-57 y Calle Chimborazo, Zámbiza Alto, parroquia Nayón, tocar el timbre 1` | Calle Principal N1-57 y Calle Chimborazo, Zámbiza Alto, Parroquia Nayón, Quito | agregar_nota |

## Nivel 3

| # | Texto sucio (entrada) | Dirección normalizada (respuesta) | Ruidos |
|---|---|---|---|
| 1 | `av Maldonado S.4-057 y Ave Napo, La Magdalena, Distrito Metropolitano de Quito` | Av. Maldonado S4-57 y Av. Napo, La Magdalena, Quito | codigo_deformado, abreviar |
| 2 | `Av. Maldonado S38-58 e Av. Guayanay Ñan, Casa 28, Chillogallo llamar al 090 000 0315` | Av. Maldonado S38-58 y Av. Guayanay Ñan, Casa 28, Chillogallo, Quito | quitar_ciudad, agregar_telefono |
| 3 | `vía a Conocoto Km 2.0, Cumbayá frente a la cancha del conjunto llamar al 090 000 0159` | vía a Conocoto Km 2.0, Parroquia Cumbayá, Quito | agregar_nota, usar_alias, agregar_telefono |
| 4 | `Av. Amazonas N69-61 entre calles Calle Machala Norte y Av. Diego de Vásconez, La Florida, llamar al llegar aquí la ubicación https://maps.app.goo.gl/dSdpdG3j3qtpII` | Av. Amazonas N69-61 entre Calle Machala Norte y Av. Diego de Vásconez, La Florida, Quito | agregar_nota, agregar_url_mapa |
| 5 | `Av. 6 de Diciembre 9928 Av. Gaspar de Villarroel, Agua Clara` | Av. 6 de Diciembre 9928 y Av. Gaspar de Villarroel, Agua Clara, Quito | quitar_conector, quitar_tildes |
| 6 | `via a Pifo Km 7.2, lt 66, Centro Pifo` | vía a Pifo Km 7.2, Lote 66, Centro, Parroquia Pifo, Quito | relleno_whatsapp, quitar_eje_codigo, quitar_tildes, abreviar |

## Nivel 4

| # | Texto sucio (entrada) | Dirección normalizada (respuesta) | Ruidos |
|---|---|---|---|
| 1 | `Av. Cardenal d la Torre S treinta y tres raya ochenta y seis Av. Morán Valverde, Casa 33, La Ferroviaria, Quito, a dos cuadras d Farmacias Medicity` | Av. Cardenal de la Torre S33-86 y Av. Morán Valverde, Casa 33, La Ferroviaria, Quito | codigo_deformado, quitar_conector, abreviaturas_chat, codigo_en_palabras, agregar_referencia |
| 2 | `cll 25 de Mayo 5-208 y Av Juan León Mera 🙏 Quito Tenis, DMQ, detrás d 📦 Farmacias Medicity` | Calle 25 de Mayo E5-208 y Av. Juan León Mera, Quito Tenis, Quito | emojis, abreviaturas_chat, abreviar, quitar_eje_codigo, agregar_referencia |
| 3 | `Casa 23, Calle Allonso de Angulo O 3 raya 80 Av. Cardenal de la Torre, La Ferroviaria, UIO` | Calle Alonso de Angulo Oe3-80 y Av. Cardenal de la Torre, Casa 23, La Ferroviaria, Quito | reordenar, codigo_deformado, typo, quitar_conector, codigo_en_palabras |
| 4 | `por la la eloy, al lado de Gran Akí, La Florida, segunda casa a mano derecha` | Av. Eloy Alfaro, La Florida, Quito | agregar_referencia, quitar_eje_codigo, usar_alias, quitar_ciudad, relleno_whatsapp |
| 5 | `e av colón quito tenis, dmq bajando de la panadería, diez de agosto n veintidós menos cincuenta y siete` | Av. 10 de Agosto N22-57 y Av. Cristóbal Colón, Quito Tenis, Quito | codigo_en_palabras, agregar_referencia, usar_alias, reordenar, minusculas |
| 6 | `la dirección es - calle montalvo, s/n - manzana 1 \| lote 60 \| centro, puwmbo` | Calle Montalvo, Manzana 1, Lote 60, Centro, Parroquia Puembo, Quito | relleno_whatsapp, typo, minusculas, reordenar, puntuacion_caotica, usar_alias |

## Nivel 5

| # | Texto sucio (entrada) | Dirección normalizada (respuesta) | Ruidos |
|---|---|---|---|
| 1 | `entregar en, s27.85 , e \| Av. Solanda ⏎ San Bartolo ⏎ casa esquinera \| Av. Maldonado` | Av. Maldonado S27-85 y Av. Solanda, San Bartolo, Quito | codigo_deformado, agregar_nota, puntuacion_caotica, quitar_tildes, relleno_whatsapp, reordenar, quitar_conector, quitar_ciudad |
| 2 | `Avda. Napo #5-87 y Ave Teniente Hugo Ortiz El Inca` | Av. Napo Oe5-87 y Av. Teniente Hugo Ortiz, El Inca, Quito | abreviaturas_chat, quitar_eje_codigo, abreviar, sector_contradictorio, quitar_ciudad, reordenar |
| 3 | `BAJANDODE LA PETROECUADOR, LUCHA DE LOS POVRES, NO FUNCIONA EL TIMBRE, LLAMAR WHATSAPP 090 000 0444 AQUÍ LA UBICACIÓN HTTPS://MAPS.APP.GOO.GL/D34PNCFHKOCOVQ` | bajando de la Petroecuador, Lucha de los Pobres, Quito | typo, quitar_conector, mayusculas, quitar_espacios, abreviar, agregar_telefono, quitar_eje_codigo, codigo_deformado, agregar_url_mapa |
| 4 | `SEÑOR ES EN BELLAVISTA 🙏 AVE LA PRENSA ENE 66 - 36 Y AV. DIEGO DE VÁSCONEZ, TORRE SOL PS. 18 DPTO. 1801, QUITO, REJA BLANCA, QUITO DESPUÉS DE LAS 5 PM` | Av. La Prensa N66-36 y Av. Diego de Vásconez, Torre Sol, Piso 18, Dpto. 1801, Bellavista, Quito | agregar_nota, codigo_deformado, reordenar, relleno_whatsapp, duplicar_info, mayusculas, abreviar, codigo_en_palabras, emojis |
| 5 | `chillogallo, antes d llegar a la bomba d gasolina, calle alonso de angulo o e cinco menos 6 esq. av. twniente hugo ortiz` | Calle Alonso de Angulo Oe5-6 y Av. Teniente Hugo Ortiz, Chillogallo, Quito | quitar_ciudad, codigo_en_palabras, abreviaturas_chat, abreviar, agregar_referencia, minusculas, typo, reordenar, codigo_deformado |
| 6 | `entregar en Casa 17 maldonado Nro 8-91 e rodrigo de chavez, Pisuli` | Av. Maldonado S8-91 y Av. Rodrigo de Chávez, Casa 17, Pisulí, Quito | usar_alias, quitar_tildes, quitar_eje_codigo, abreviar, codigo_deformado, reordenar, quitar_ciudad, relleno_whatsapp, sector_contradictorio |

import arcpy
import os
import zipfile

# ==========================================================
# CONFIGURAÇÕES QUE O USUÁRIO DEVE EDITAR ANTES DE RODAR
# ==========================================================
# 1) Atualize os caminhos abaixo (BASE_IMOVEL, GEO_SARE, CAR)
# 2) Confirme se existe Uso Restrito (TEM_USO_RESTRITO = True/False)
# 3) Verifique os nomes dos arquivos .shp na seção "CAMADAS DE ENTRADA"
# ==========================================================

# --- Caminhos principais do imóvel (EDITAR) ---
BASE_IMOVEL = r"D:\youx\1_Projetos\SACI_SARE\01_IMOVEIS\S-AG-100455-Eldorado Santo Antonio Das Corujas"  # Pasta do imóvel
GEO_SARE = r"D:\youx\1_Projetos\SACI_SARE\01_IMOVEIS\S-AG-100455-Eldorado Santo Antonio Das Corujas\SARE\COLHEITA\S2AB-ELDORADO e S2AC-SANTO ANTÔNIO DAS CORUJAS\GEO"  # Pasta GEO do SARE (camada fornecida pelo cliente)
CAR = r"D:\youx\1_Projetos\SACI_SARE\01_IMOVEIS\S-AG-100455-Eldorado Santo Antonio Das Corujas\SACI\GEO\CAR_Proposto"  # Pasta GEO do CAR (uso do solo)

TEM_USO_RESTRITO = True  # True = temos uso restrito | False = não temos uso restrito

arcpy.env.workspace = BASE_IMOVEL
arcpy.env.overwriteOutput = True
arcpy.env.qualifiedFieldNames = False

# =============================
# CAMADAS DE ENTRADA - Conferir e atualizar os nomes dos .shp nas pastas.
# =============================

camada_sare = os.path.join(GEO_SARE, "SARE_Cliente.shp") # indicar nome do arquivo dentro do GEO SARE, CAMADA PRINCIPAL fornecida pelo cliente.

app_car = os.path.join(CAR, "APP_SACI.shp") # indicar nome do arquivo dentro da pasta CAR. ATENÇÃO: Sempre usar a APP do SACI.
rvn_car = os.path.join(CAR, "Vegetacao.shp") # indicar nome do arquivo dentro da pasta CAR, caso nomenclaturas diferentes.
rl_car = os.path.join(CAR, "RL_Proposta.shp") # indicar nome do arquivo dentro da pasta CAR, caso nomenclaturas diferentes.
uso_restrito_car = os.path.join(CAR, "Uso_Restrito.shp") # indicar nome do arquivo dentro da pasta CAR, caso nomenclaturas diferentes, caso não tenha uso restrito não é necessário o nome desse .shp.

# =============================
# CAMADAS DE SAÍDA
# =============================

sare_app = os.path.join(GEO_SARE, "UP_RIMA_em_APP.shp")
sare_rl = os.path.join(GEO_SARE, "UP_RIMA_em_RL_fora_APP.shp")
sare_uso_restrito = os.path.join(GEO_SARE, "RIMA_em_Uso_Restrito.shp")
sare_uso_comum = os.path.join(GEO_SARE, "RIMA_em_Uso_Comum.shp")
sare_vegetacao = os.path.join(GEO_SARE, "UP_RIMA_em_RVN.shp")

# =============================
# CAMADAS TEMPORÁRIAS
# =============================

sare_menos_app = os.path.join(GEO_SARE, "SARE_menos_APP_temp.shp")
sare_menos_app_menos_rvn = os.path.join(GEO_SARE, "SARE_menos_APP_menos_RVN_temp.shp")
sare_menos_app_menos_rl = os.path.join(GEO_SARE, "SARE_menos_APP_menos_RL_temp.shp")
sare_em_app = os.path.join(GEO_SARE, "SARE_em_APP_temp.shp")
sare_menos_app_menos_rl_menos_rvn = os.path.join(GEO_SARE, "SARE_menos_APP_menos_RL_menos_RVN_temp.shp")

temporarias = [
    sare_menos_app,
    sare_menos_app_menos_rvn,
    sare_menos_app_menos_rl,
    sare_em_app,
    sare_menos_app_menos_rl_menos_rvn
]

# =============================
# PROCESSAMENTOS
# =============================

# --- APP ---
arcpy.analysis.Clip(camada_sare, app_car, sare_em_app)
arcpy.analysis.Erase(sare_em_app, rvn_car, sare_app)

# --- Base: SARE sem APP ---
arcpy.analysis.Erase(camada_sare, app_car, sare_menos_app)

# --- RL fora da APP ---
arcpy.analysis.Erase(sare_menos_app, rvn_car, sare_menos_app_menos_rvn)
arcpy.analysis.Clip(sare_menos_app_menos_rvn, rl_car, sare_rl)

# --- Base sem APP e sem RL ---
arcpy.analysis.Erase(sare_menos_app, rl_car, sare_menos_app_menos_rl)
arcpy.analysis.Erase(sare_menos_app_menos_rl, rvn_car, sare_menos_app_menos_rl_menos_rvn)

# --- Uso Restrito e Uso Comum ---
if TEM_USO_RESTRITO:
    arcpy.analysis.Clip(sare_menos_app_menos_rl_menos_rvn, uso_restrito_car, sare_uso_restrito)
    arcpy.analysis.Erase(sare_menos_app_menos_rl_menos_rvn, uso_restrito_car, sare_uso_comum)

else:
    arcpy.management.CopyFeatures(sare_menos_app_menos_rl_menos_rvn, sare_uso_comum) 

# --- Vegetação Nativa ---
arcpy.analysis.Clip(camada_sare, rvn_car, sare_vegetacao)

# =============================
# LIMPEZA DAS TEMPORÁRIAS
# =============================

for camada in temporarias:
    if arcpy.Exists(camada):
        arcpy.management.Delete(camada)
        print(f"Camada temporária removida: {os.path.basename(camada)}")

print("Processamento SARE finalizado com sucesso ✅")

# =============================
# CONVERSÃO DE PROJEÇÃO PARA EPSG 4326
# =============================

new_projection = arcpy.SpatialReference(4326)  # EPSG WGS 84
arcpy.env.workspace = GEO_SARE

feature_classes = arcpy.ListFeatureClasses("*.shp")

for fc in feature_classes:
    print(f"Definindo projeção para {fc}...")
    arcpy.DefineProjection_management(fc, new_projection)

print("Projeções definidas com sucesso ✅")

# =============================
# REMOVER Z/M
# =============================

for fc in feature_classes:
    fc_path = os.path.join(GEO_SARE, fc)
    temp_fc = os.path.join(GEO_SARE, f"{os.path.splitext(fc)[0]}_noZM.shp")
    
    print(f"Removendo Z/M de {fc}...")
    
    # Criar um novo shapefile vazio com mesma geometria, mas sem Z/M
    geom_type = arcpy.Describe(fc_path).shapeType
    arcpy.management.CreateFeatureclass(
        out_path=GEO_SARE,
        out_name=os.path.basename(temp_fc),
        geometry_type=geom_type,
        spatial_reference=arcpy.Describe(fc_path).spatialReference,
        has_m="DISABLED",
        has_z="DISABLED"
    )
    
    # Copiar os registros do shapefile original para o novo
    arcpy.management.Append(
        inputs=fc_path,
        target=temp_fc,
        schema_type="NO_TEST"
    )
    
    # Substituir o shapefile original pelo sem Z/M
    arcpy.management.Delete(fc_path)
    arcpy.management.Rename(temp_fc, fc)

print("Z/M removidos de todos os shapefiles ✅")

# =============================
# DISSOLVE POR CLASSE + EXPLODE
# =============================

print("Dissolvendo por Classe e explodindo camadas...")

camadas_processar = [
    sare_app,
    sare_rl,
    sare_uso_restrito,
    sare_uso_comum,
    sare_vegetacao
]

for fc in camadas_processar:
    
    if arcpy.Exists(fc) and int(arcpy.management.GetCount(fc)[0]) > 0:
        
        print(f"Processando: {os.path.basename(fc)}")
        
        dissolve_temp = os.path.join(GEO_SARE, "temp_dissolve.shp")
        explode_temp = os.path.join(GEO_SARE, "temp_explode.shp")
        
        # DISSOLVE
        arcpy.management.Dissolve(
            in_features=fc,
            out_feature_class=dissolve_temp,
            dissolve_field=""
        )
        
        # EXPLODE
        arcpy.management.MultipartToSinglepart(
            in_features=dissolve_temp,
            out_feature_class=explode_temp
        )
        
        # Substituir camada original
        arcpy.management.Delete(fc)
        arcpy.management.Rename(explode_temp, os.path.basename(fc))
        arcpy.management.Delete(dissolve_temp)
        
        print(f"✔ Finalizado: {os.path.basename(fc)}")
        
    else:
        print(f"Ignorado (vazio ou inexistente): {os.path.basename(fc)}")

# =============================
# CAMADA FINAL DE ENTREGA AO CLIENTE
# =============================

saida_camadas = [
    (sare_app, "UP e RIMA em APP"),
    (sare_rl, "UP e RIMA em RL fora da APP"),
    (sare_uso_restrito, "RIMA em Uso Restrito"),
    (sare_uso_comum, "RIMA em Uso Comum"),
    (sare_vegetacao, "UP e RIMA em Vegetação Nativa")
]

GEO_FINAL = GEO_SARE
shp_final = os.path.join(GEO_FINAL, "Adequação_Exóticas.shp")

camadas_para_dissolve = []

# Preparar camadas válidas e adicionar campo 'Classe'
for fc_path, classe_nome in saida_camadas:
    if arcpy.Exists(fc_path) and int(arcpy.management.GetCount(fc_path)[0]) > 0:
        # Adicionar campo 'Classe'
        if "Classe" not in [f.name for f in arcpy.ListFields(fc_path)]:
            arcpy.management.AddField(fc_path, "Classe", "TEXT", field_length=50)
        arcpy.management.CalculateField(fc_path, "Classe", f"'{classe_nome}'", "PYTHON3")
        camadas_para_dissolve.append(fc_path)
    else:
        if arcpy.Exists(fc_path):
            arcpy.management.Delete(fc_path)
            print(f"Camada vazia removida: {os.path.basename(fc_path)}")

# Criar uma lista temporária para armazenar camadas dissolvidas
dissolved_layers = []

for fc in camadas_para_dissolve:
    temp_dissolve = os.path.join(GEO_FINAL, f"{os.path.splitext(os.path.basename(fc))[0]}_dissolve.shp")
    arcpy.management.Dissolve(fc, temp_dissolve, dissolve_field="Classe")
    dissolved_layers.append(temp_dissolve)
    print(f"Camada dissolvida criada: {os.path.basename(temp_dissolve)}")

# Unir todas as camadas dissolvidas em um shapefile final
if dissolved_layers:
    arcpy.management.Merge(dissolved_layers, shp_final)
    print(f"Shapefile final unificado por Classe criado: {shp_final} ✅")
    
    # Limpar temporários dissolvidos
    for temp_fc in dissolved_layers:
        arcpy.management.Delete(temp_fc)
else:
    print("Nenhuma camada válida encontrada para dissolver. Shapefile final não criado ❌")

# =============================
# CRIAR CAMPO ÁREA E CALCULAR EM HECTARES
# =============================

print("Iniciando cálculo de áreas em hectares...")

shapes_area = [
    sare_app,
    sare_rl,
    sare_uso_restrito,
    sare_uso_comum,
    sare_vegetacao,
    shp_final
]

for shapes in shapes_area:
    
    if arcpy.Exists(shapes) and int(arcpy.management.GetCount(shapes)[0]) > 0:
        
        campos_existentes = [f.name for f in arcpy.ListFields(shapes)]
        
        # Criar campo se não existir
        if "area_ha" not in campos_existentes:
            arcpy.management.AddField(shapes, "area_ha", "DOUBLE")
        
        # Calcular área geodésica em hectares
        arcpy.management.CalculateGeometryAttributes(
            in_features=shapes,
            geometry_property="area_ha AREA_GEODESIC",
            area_unit="HECTARES",
            coordinate_system=arcpy.SpatialReference(4326)
        )
        
        print(f"Área calculada para: {os.path.basename(shapes)} ✅")
        
    else:
        print(f"Ignorado (vazio ou inexistente): {os.path.basename(shapes)}")

# =============================
# ZIPAR OS SHAPEFILES FINAIS
# =============================

extensoes = ['.shp', '.shx', '.dbf', '.prj']

feature_classes = arcpy.ListFeatureClasses("*.shp")

for fc in feature_classes:
    base_nome = os.path.splitext(fc)[0]
    zip_path = os.path.join(GEO_SARE, f"{base_nome}.zip")

    with zipfile.ZipFile(zip_path, 'w') as zipf:
        for ext in extensoes:
            arquivo_ext = os.path.join(GEO_SARE, f"{base_nome}{ext}")
            if os.path.exists(arquivo_ext):
                zipf.write(arquivo_ext, os.path.basename(arquivo_ext))
                print(f"- Adicionado ao zip: {arquivo_ext}")
            else:
                print(f"- Ignorado (não encontrado): {arquivo_ext}")

print("Todos os shapefiles finais foram zipados com sucesso ✅")
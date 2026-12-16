# Espadas low-poly para Roblox

![preview](preview.png)

| Arquivo | Espada | Triângulos |
|---|---|---|
| `export/Sword_Steampunk.fbx` | Steampunk (engrenagens + manômetro) | 1710 |
| `export/Sword_Ice.fbx` | Cristal de gelo | 332 |
| `export/Sword_Cosmic.fbx` | Cósmica (constelações + orbe) | 1246 |
| `export/Sword_Egyptian.fbx` | Egípcia (escaravelho alado) | 1036 |
| `export/Sword_Corrupted.fbx` | Corrompida (runas verdes) | 672 |

Limite do Roblox: 20.000 triângulos por MeshPart, então elas ficam bem abaixo.

- Cada espada é **uma única mesh** (vira 1 MeshPart) e usa **uma textura de paleta** de 256x512 (`export/sword_palette.png`), compartilhada pelas 5 e já embutida em cada `.fbx`.
- Escala: 1 unidade do Blender = 1 stud, então cada espada tem cerca de 5 studs de altura.
- Origem no **centro do cabo**, com a lâmina para cima (+Y no Roblox), o que facilita usar como `Handle` de um `Tool`.
- Também há `.obj` + `.mtl` e o `swords.blend` com as 5 lado a lado.

## Importar no Roblox Studio
1. **Home → Import 3D** e escolha o `.fbx`.
2. Nas configurações de importação, confira o tamanho. Se aparecer muito grande ou pequena, ajuste **Scale Unit** (use *Stud*).
3. Se a textura não vier junto, faça upload de `sword_palette.png` (Asset Manager) e coloque o ID em `MeshPart.TextureID`.
4. Para virar uma ferramenta: crie um `Tool`, coloque o MeshPart dentro e renomeie-o para `Handle`. Depois ajuste `Tool.Grip` se quiser mudar o ângulo da empunhadura.

**Atalho:** depois de importar os 5 `.fbx`, abra **View → Command Bar**, cole o conteúdo de `make_tools.lua` e aperte Enter. Ele faz o seguinte para cada espada:
- cria um `Tool` em `StarterPack` com o MeshPart como `Handle`;
- ajusta o `Grip` para o cabo ficar na mão;
- adiciona luz nas espadas de gelo, cósmica e corrompida.

Dá para desfazer com Ctrl+Z.

Dica de brilho: para as runas verdes ou o cristal de gelo brilharem, adicione um `PointLight` ou `ParticleEmitter` dentro do Handle.

## Regerar / editar
`generate_swords.py` cria tudo do zero. Para rodar, abra no Blender (aba *Scripting*, depois *Run Script*) ou use `python generate_swords.py <pasta_saida>` com o módulo `bpy`. As cores ficam na lista `PAL` e cada espada tem a própria função (`sword_ice`, `sword_cosmic`, ...).

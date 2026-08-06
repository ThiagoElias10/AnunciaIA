  const API = "http://127.0.0.1:5000";
        let dadosAtuais = null;
        function lerDados() {
            const caracteristicas = document.getElementById("caracteristicas").value
                .split("\n").map(s => s.trim()).filter(Boolean);
            return {
                nome: document.getElementById("nome").value.trim(),
                marca: document.getElementById("marca").value.trim(),
                modelo: document.getElementById("modelo").value.trim(),
                cor: document.getElementById("cor").value.trim(),
                tamanho: document.getElementById("tamanho").value.trim(),
                condicao: document.getElementById("condicao").value,
                quantidade: document.getElementById("quantidade").value,
                keyword: document.getElementById("keyword").value.trim(),
                caracteristicas: caracteristicas,
                garantia: document.getElementById("garantia").value.trim(),
                custo: parseFloat(document.getElementById("custo").value) || 0,
                comissao: parseFloat(document.getElementById("comissao").value) || 0,
                taxa_fixa: parseFloat(document.getElementById("taxa_fixa").value) || 0,
                frete: parseFloat(document.getElementById("frete").value) || 0,
                margem: parseFloat(document.getElementById("margem").value) || 0
            };
        }
        function mostrarAviso(msg) {
            const aviso = document.getElementById("aviso");
            aviso.style.display = msg ? "block" : "none";
            aviso.textContent = msg;
        }
        async function post(caminho, corpo) {
            const resposta = await fetch(API + caminho, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(corpo)
            });
            if (!resposta.ok) {
                const erro = await resposta.json().catch(() => ({}));
                throw new Error(erro.erro || "Erro na requisição");
            }
            return resposta.json();
        }
        async function gerarAnuncio() {
            mostrarAviso("");
            const d = lerDados();
            if (!d.nome) { mostrarAviso("Informe o nome do produto."); return; }
            try {
                const t = await post("/api/gerar-titulo", d);
                dadosAtuais = { ...d, titulo: t.titulos[0] };
                await carregarDetalhes(dadosAtuais.titulo);
                renderTitulos(t.titulos);
                renderFinanceiro();
                document.getElementById("resultado").hidden = false;
            } catch (e) { mostrarAviso(e.message); }
        }
        async function carregarDetalhes(titulo) {
            const d = lerDados();
            const [k, desc] = await Promise.all([
                post("/api/keywords", { titulo: titulo, extras: d.keyword ? [d.keyword] : [] }),
                post("/api/descricao", { titulo: titulo, marca: d.marca, caracteristicas: d.caracteristicas, condicao: d.condicao, garantia: d.garantia })
            ]);
            dadosAtuais.keywords = k.keywords;
            dadosAtuais.descricao = desc.descricao;
            renderChips(k.keywords);
            document.getElementById("descricao").textContent = desc.descricao;
        }
        function renderTitulos(titulos) {
            const lista = document.getElementById("lista-titulos");
            lista.innerHTML = "";
            titulos.forEach(t => {
                const li = document.createElement("li");
                const span = document.createElement("span");
                span.textContent = t;
                const btn = document.createElement("button");
                btn.textContent = "Usar";
                btn.onclick = async () => {
                    dadosAtuais.titulo = t;
                    document.querySelectorAll(".titulos li").forEach(x => x.classList.remove("selecionado"));
                    li.classList.add("selecionado");
                    await carregarDetalhes(t);
                };
                li.appendChild(span);
                li.appendChild(btn);
                lista.appendChild(li);
            });
        }
        function renderChips(keywords) {
            const div = document.getElementById("chips");
            div.innerHTML = "";
            keywords.forEach(k => {
                const chip = document.createElement("span");
                chip.className = "chip";
                chip.textContent = k;
                div.appendChild(chip);
            });
        }
        async function renderFinanceiro() {
            const d = lerDados();
            const p = await post("/api/preco", {
                custo: d.custo, comissao: d.comissao,
                taxa_fixa: d.taxa_fixa, frete: d.frete, margem: d.margem
            });
            dadosAtuais.preco_venda = p.preco_venda;
            dadosAtuais.lucro_liquido = p.lucro_liquido;
            document.getElementById("financas").innerHTML = [
                { r: "Preço de venda", v: "R$ " + p.preco_venda.toFixed(2), destaque: true },
                { r: "Custo", v: "R$ " + d.custo.toFixed(2) },
                { r: "Comissão", v: d.comissao + "%" },
                { r: "Taxa fixa", v: "R$ " + d.taxa_fixa.toFixed(2) },
                { r: "Frete", v: "R$ " + d.frete.toFixed(2) },
                { r: "Lucro líquido", v: "R$ " + p.lucro_liquido.toFixed(2), destaque: true }
            ].map(f => `
                <div class="fin ${f.destaque ? "destaque" : ""}">
                    <div class="valor">${f.v}</div>
                    <div class="rotulo">${f.r}</div>
                </div>`).join("");
        }
        async function salvarAnuncio() {
            if (!dadosAtuais) { mostrarAviso("Gere o anúncio primeiro."); return; }
            try {
                await post("/api/anuncio", dadosAtuais);
                mostrarAviso("");
                await carregarHistorico();
            } catch (e) { mostrarAviso(e.message); }
        }
        async function carregarHistorico() {
            const div = document.getElementById("conteudo-historico");
            const resposta = await fetch(API + "/api/anuncios");
            const itens = await resposta.json();
            if (itens.length === 0) {
                div.innerHTML = '<div class="vazio">Nenhum anúncio salvo ainda.</div>';
                return;
            }
            const linhas = itens.map(a => `
                <tr>
                    <td>${a.id}</td>
                    <td>${a.titulo}</td>
                    <td>R$ ${parseFloat(a.preco_venda).toFixed(2)}</td>
                    <td style="color:#4ade80">R$ ${parseFloat(a.lucro_liquido).toFixed(2)}</td>
                    <td>${a.criado_em}</td>
                </tr>`).join("");
            div.innerHTML = `
                <table class="tabela">
                    <thead><tr><th>#</th><th>Título</th><th>Preço</th><th>Lucro</th><th>Criado em</th></tr></thead>
                    <tbody>${linhas}</tbody>
                </table>`;
        }
        document.getElementById("btn-gerar").onclick = gerarAnuncio;
        document.getElementById("btn-salvar").onclick = salvarAnuncio;
        document.getElementById("btn-recarregar").onclick = carregarHistorico;

        carregarHistorico();
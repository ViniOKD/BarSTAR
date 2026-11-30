import { useEffect, useRef, useState } from "react";
import { FormAberturaComanda } from "./components/cliente/FormAberturaComanda";
import Sidebar from "./components/cliente/Sidebar";
import Bebidas from "./pages/cliente/Bebidas";
import Comidas from "./pages/cliente/Comidas";
import Comanda from "./pages/cliente/Comanda";
import PromocoesCliente from "./pages/cliente/PromocoesCliente";
import Login from "./pages/Login";
import PainelGerente from "./pages/gerente/PainelGerente";
import { SidebarGerente } from "./components/gerente/SidebarGerente";
import RotaProtegida from "./components/comum/RotaProtegida";
import PainelCozinha from "./pages/cozinha/PainelCozinha";
import DisponibilidadeCozinha from "./pages/cozinha/DisponibilidadeCozinha";
import PainelBar from "./pages/bar/PainelBar";
import DisponibilidadeBar from "./pages/bar/DisponibilidadeBar";
import { SidebarCozinha } from "./components/preparo/SidebarCozinha";
import { SidebarBar } from "./components/preparo/SidebarBar";
import Usuarios from "./pages/gerente/Usuarios";
import Mesas from "./pages/gerente/Mesas";
import Categorias from "./pages/gerente/Categorias";
import Produtos from "./pages/gerente/Produtos";
import Promocoes from "./pages/gerente/Promocoes";
import Historico from "./pages/gerente/Historico";
import Pedidos from "./components/cliente/Pedidos";
import { useMensagemTemporaria } from "./hooks/useMensagemTemporaria";
import { mensagemDoErro, requisicaoApi } from "./utils/api";
import { atualizarPrecosCarrinho, aplicarPrecosAlterados, dadosEnvioPedido } from "./utils/carrinho";
import PainelGarcom from "./pages/garcom/PainelGarcom";
import SolicitacoesGarcom from "./pages/garcom/SolicitacoesGarcom";
import PedidosGarcom from "./pages/garcom/PedidosGarcom";
import { SidebarGarcom } from "./components/garcom/SidebarGarcom";
import FecharConta from "./pages/garcom/FecharConta";
import ModalProduto from "./components/cliente/ModalProduto";

const telasGerente = {
  "/gerente": <PainelGerente />,
  "/gerente/usuarios": <Usuarios />,
  "/gerente/mesas": <Mesas />,
  "/gerente/categorias": <Categorias />,
  "/gerente/produtos": <Produtos />,
  "/gerente/promocoes": <Promocoes />,
  "/gerente/historico": <Historico />,
};

const telasGarcom = {
  "/garcom": <PainelGarcom />,
  "/garcom/solicitacoes": <SolicitacoesGarcom />,
  "/garcom/pedidos": <PedidosGarcom />,
};

const telasCozinha = {
  "/cozinha": <PainelCozinha />,
  "/cozinha/disponibilidade": <DisponibilidadeCozinha />,
};

const telasBar = {
  "/bar": <PainelBar />,
  "/bar/disponibilidade": <DisponibilidadeBar />,
};

export default function App() {
  // Lê a rota atual da URL do navegador
  const [paginaAtual, setPaginaAtual] = useState(window.location.pathname);
  const [categoriaAtual, setCategoriaAtual] = useState("bebidas");
  const [itensComanda, setItensComanda] = useState([]);
  const [pedidosAberto, setPedidosAberto] = useState(false);
  const [itensPedido, setItensPedido] = useState([]);
  const [itemEmEdicao, setItemEmEdicao] = useState(null);
  const [sugestaoSelecionada, setSugestaoSelecionada] = useState(null);
  const [enviandoPedido, setEnviandoPedido] = useState(false);
  const [atualizandoPedido, setAtualizandoPedido] = useState(false);
  const [erroPedido, setErroPedido] = useState("");
  const [avisoPedido, setAvisoPedido] = useState("");
  const [erroComanda, setErroComanda] = useState("");
  // Resultado do botão "Chamar garçom"; some sozinho depois de alguns segundos.
  const [avisoAtendimento, setAvisoAtendimento] = useMensagemTemporaria(4000);
  const [solicitacoesPendentes, setSolicitacoesPendentes] = useState([]);
  const [solicitacaoFechamento, setSolicitacaoFechamento] = useState(null);
  const [pedidosPendentes, setPedidosPendentes] = useState(0);
  const operacaoPedido = useRef(false);

  async function abrirPedidos() {
    if (operacaoPedido.current) return;
    operacaoPedido.current = true;
    setPedidosAberto(true);
    setAtualizandoPedido(true);
    setErroPedido("");
    setAvisoPedido("");
    try {
      const resposta = await requisicaoApi("/api/itens/?disponivel=true", { cache: "no-store" });
      const produtos = resposta.results ?? resposta;
      const atualizadas = atualizarPrecosCarrinho(itensPedido, produtos);
      setItensPedido(atuais => atualizarPrecosCarrinho(atuais, produtos));
      if (atualizadas.some(item => item.disponivel === false)) {
        setAvisoPedido("Há produtos indisponíveis. Remova-os ou atualize os preços antes de enviar.");
      } else if (atualizadas.some((item, indice) =>
        item.preco_atual !== itensPedido[indice].preco_atual ||
        item.promocao_atual?.id !== itensPedido[indice].promocao_atual?.id)) {
        setAvisoPedido("Os preços ou promoções foram atualizados. Confira os valores antes de enviar.");
      }
    } catch {
      setErroPedido("Não foi possível conferir os preços. Atualize os preços para tentar novamente.");
    } finally {
      operacaoPedido.current = false;
      setAtualizandoPedido(false);
    }
  }

  function adicionarItemPedido(item) {
    setItensPedido((itensAtuais) => [
      ...itensAtuais,
      {
        ...item,
        idItemPedido: crypto.randomUUID(),
      },
    ]);
  }

  function atualizarItemPedido(itemAtualizado) {
    setItensPedido((itensAtuais) =>
      itensAtuais.map((item) =>
        item.idItemPedido === itemAtualizado.idItemPedido
          ? {
              ...item,
              quantidade: itemAtualizado.quantidade,
              observacoes: itemAtualizado.observacoes,
            }
          : item
      )
    );

    setItemEmEdicao(null);
  }

  function removerItemPedido(idItemPedido) {
    setItensPedido((itensAtuais) =>
      itensAtuais.filter(
        (item) => item.idItemPedido !== idItemPedido
      )
    );
  }

  function editarItemPedido(item) {
    setItemEmEdicao(item);
    setCategoriaAtual(
      item.categoria.tipo_categoria === "BEBIDA" ? "bebidas" : "comidas"
    );
    setPedidosAberto(false);
  }

  async function enviarPedido() {
    if (operacaoPedido.current || itensPedido.length === 0 || erroPedido ||
        itensPedido.some(item => item.disponivel === false)) return;
    const idComanda = localStorage.getItem("id_comanda");

    if (!idComanda) {
      setErroPedido("Não foi possível identificar a comanda. Procure o atendimento.");
      return;
    }

    operacaoPedido.current = true;
    setEnviandoPedido(true);
    setErroPedido("");
    setAvisoPedido("");
    try {
      const idsEnviados = new Set(itensPedido.map(item => item.idItemPedido));
      await requisicaoApi("/api/enviar-pedido/", {
        method: "POST",
        body: JSON.stringify(dadosEnvioPedido(idComanda, itensPedido)),
      });
      setItensPedido(atuais => atuais.filter(item => !idsEnviados.has(item.idItemPedido)));
      setPedidosAberto(false);
      setAvisoPedido("Pedido enviado para preparo!");
    } catch (erro) {
      if (erro.status === 409 && erro.dados?.codigo === "PRECO_ALTERADO") {
        setItensPedido(atuais => aplicarPrecosAlterados(atuais, erro.dados.itens_atualizados));
        setAvisoPedido("Os preços ou promoções mudaram. Confira os novos valores e confirme novamente.");
        try {
          // O conflito não contém o preço normal atualizado; recarrega o cadastro antes da confirmação.
          const resposta = await requisicaoApi("/api/itens/?disponivel=true", { cache: "no-store" });
          setItensPedido(atuais => atualizarPrecosCarrinho(atuais, resposta.results ?? resposta));
        } catch {
          setErroPedido("Não foi possível conferir os novos preços. Atualize os preços antes de confirmar.");
        }
      } else {
        setErroPedido(erro.message || "Não foi possível enviar o pedido. Tente novamente.");
      }
    } finally {
      operacaoPedido.current = false;
      setEnviandoPedido(false);
    }
  }
  
  async function chamarGarcom() {
    try {
      const idComanda = localStorage.getItem("id_comanda");

      if (!idComanda) {
        throw new Error("Não foi possível identificar a comanda.");
      }

      await requisicaoApi("/api/solicitacoes/", {
        method: "POST",
        body: JSON.stringify({
          tipo: "ATENDIMENTO",
          comanda: Number(idComanda),
        }),
      });

    setAvisoAtendimento("Solicitação enviada! Aguarde o garçom.");
    } catch (erro) {
      setAvisoAtendimento(mensagemDoErro(erro));
    }
  }

  function abrirTelaFechamento(solicitacao) {
    setSolicitacaoFechamento(solicitacao);
    setPaginaAtual("/garcom/fechar-conta");
  }

  function voltarParaSolicitacoes() {
    setSolicitacaoFechamento(null);
    setPaginaAtual("/garcom/solicitacoes");
  }
  // Consulta a API enquanto a tela da comanda estiver aberta.
  useEffect(() => {
    if (paginaAtual !== "/comanda") return;

    const buscarComanda = async () => {
      try {
        const idMesa = localStorage.getItem("id_mesa_tablet");

        if (!idMesa) {
          setItensComanda([]);
          return;
        }

        const dados = await requisicaoApi(`/api/mesas/${idMesa}/comanda/`, {
          cache: "no-store",
        });

        // Junta os itens de todos os pedidos da comanda.
        const itens = (dados.pedidos ?? []).flatMap((pedido) =>
          (pedido.itens ?? []).map((item) => ({
            // Mantém nome, status e dados da promoção; a tela usa "preco".
            ...item,
            preco: item.preco_unitario,
          }))
        );

        setItensComanda(itens);
        setErroComanda("");
      } catch (erro) {
        if (erro.status === 404) {
          // O garçom finalizou a comanda: libera o tablet para o próximo cliente.
          localStorage.removeItem("comandaAtiva");
          localStorage.removeItem("id_comanda");
          setItensComanda([]);
          setItensPedido([]);
          setErroComanda("");
          setPaginaAtual("/");
          return;
        }
        // Em falha de conexão mantém os itens já carregados e avisa.
        setErroComanda(mensagemDoErro(erro));
      }
    };

    buscarComanda();

    const intervalo = setInterval(buscarComanda, 5000);

    return () => clearInterval(intervalo);
  }, [paginaAtual]);

  useEffect(() => {
    const estaNaAreaGarcom =
      Object.hasOwn(telasGarcom, paginaAtual) ||
      paginaAtual === "/garcom/fechar-conta";

    if (!estaNaAreaGarcom) return;
    async function buscarSolicitacoes() {
      try {
        // O contador só precisa das pendentes, não do histórico inteiro.
        const resposta = await fetch("/api/solicitacoes/?status=PENDENTE");

        if (!resposta.ok) {
          throw new Error("Não foi possível consultar as solicitações.");
        }

        const dados = await resposta.json();

        const lista = Array.isArray(dados)
          ? dados
          : dados.results ?? [];

        const pendentes = lista.filter(
          solicitacao => solicitacao.status === "PENDENTE"
        );

        setSolicitacoesPendentes(pendentes);

      } catch (erro) {
        console.error("Erro ao consultar solicitações:", erro);
      }
    }

  async function buscarPedidosProntos() {
  try {
    const dados = await requisicaoApi("/api/pedidos/", {
      cache: "no-store",
    });

    const lista = Array.isArray(dados)
      ? dados
      : dados.results ?? [];

    const quantidade = lista.reduce(
      (total, pedido) =>
        total +
        (pedido.itens_pedido ?? []).filter(
          (item) => item.status === "PRONTO"
        ).length,
      0
    );

    setPedidosPendentes(quantidade);
  } catch (erro) {
    console.error("Erro ao consultar pedidos prontos:", erro);
  }
}

  buscarSolicitacoes();
  buscarPedidosProntos();

  const intervalo = setInterval(() => {
    buscarSolicitacoes();
    buscarPedidosProntos();
  }, 5000);

    return () => clearInterval(intervalo);
  }, [paginaAtual]);

  // Verifica se o usuário está na tela inicial/abertura de comanda
  const isTelaInicial = paginaAtual === "/" || paginaAtual === "/abrir-comanda";

  // Se for a Tela Inicial de Abertura de Comanda
  if (isTelaInicial) {
    return (
      <FormAberturaComanda 
        aoSucesso={() => setPaginaAtual("/cardapio")} 
      />
    );
  }

  // "/configuracoes" e "/login/garcom" são endereços antigos do login, mantidos para links salvos.
  if (["/login", "/configuracoes", "/login/garcom"].includes(paginaAtual)) {
    return <Login />;
  }
  
  if (Object.hasOwn(telasGerente, paginaAtual)) {
    return (
      <RotaProtegida cargos={["GERENTE"]}>
        <SidebarGerente paginaAtual={paginaAtual}  />
        <main className="ml-64 min-h-screen bg-fundo p-8">
          {telasGerente[paginaAtual]}
        </main>
      </RotaProtegida>
    );
  }

  // Telas do garçom
  if (paginaAtual === "/garcom/fechar-conta") {
    return (
      <RotaProtegida cargos={["GARCOM", "GERENTE"]}>
        <SidebarGarcom paginaAtual={paginaAtual} quantidadePendentes={solicitacoesPendentes.length} quantidadePedidosPendentes={pedidosPendentes}/>
        <main className="ml-64 min-h-screen bg-fundo p-8">
          <FecharConta
            solicitacao={solicitacaoFechamento}
            onVoltar={voltarParaSolicitacoes}
          />
        </main>
      </RotaProtegida>
    );
  }
  
    if (Object.hasOwn(telasGarcom, paginaAtual)) {
    return (
      <RotaProtegida cargos={["GARCOM", "GERENTE"]}>
        <SidebarGarcom
          paginaAtual={paginaAtual}
          quantidadePendentes={solicitacoesPendentes.length}
          quantidadePedidosPendentes={pedidosPendentes}
        />

        <main className="ml-64 min-h-screen bg-fundo p-8">
          {paginaAtual === "/garcom/solicitacoes" ? (
            <SolicitacoesGarcom
              onFecharConta={abrirTelaFechamento}
            />
          ) : (
            telasGarcom[paginaAtual]
          )}
        </main>
      </RotaProtegida>
    );
  }

  if (Object.hasOwn(telasCozinha, paginaAtual)) {
  return (
    <RotaProtegida cargos={["COZINHA"]}>
      <SidebarCozinha paginaAtual={paginaAtual} />

      <main className="ml-64 min-h-screen bg-fundo p-8">
        {telasCozinha[paginaAtual]}
      </main>
    </RotaProtegida>
  );
}

if (Object.hasOwn(telasBar, paginaAtual)) {
  return (
    <RotaProtegida cargos={["BAR"]}>
      <SidebarBar paginaAtual={paginaAtual} />

      <main className="ml-64 min-h-screen bg-fundo p-8">
        {telasBar[paginaAtual]}
      </main>
    </RotaProtegida>
  );
}

  // Se já passou possui comanda, exibe a estrutura completa do Cardápio
  return (
    <div className="flex w-full min-h-screen bg-[#F4F0E5]">
      
      <Sidebar
        paginaAtual={paginaAtual}
        onNavegar={setPaginaAtual}
        onSelecionarCategoria={setCategoriaAtual}
        onChamarGarcom={chamarGarcom}
      />
      <main className="ml-64 flex-1 p-6">
        {avisoAtendimento && (
          <p role="status" className="mb-4 rounded-lg border border-hover bg-destaque p-3">{avisoAtendimento}</p>
        )}

        {(paginaAtual === "/cardapio" || paginaAtual === "/promocoes") && (
          <div className="mb-6 flex justify-end">
            <button
              type="button"
              onClick={abrirPedidos}
              disabled={atualizandoPedido || enviandoPedido}
              aria-label="Abrir pedidos"
              className="relative flex min-h-11 items-center gap-2 rounded-lg
                        border border-hover bg-white px-4 py-2 font-bold
                        text-header shadow-sm transition-colors
                        hover:bg-destaque focus-visible:outline-2
                        focus-visible:outline-offset-2 focus-visible:outline-hover"
            >
              <svg
                aria-hidden="true"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                className="size-6"
              >
                <path
                  d="M6 7h15l-2 10H8L6 3H3"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                <circle cx="9" cy="21" r="1" />
                <circle cx="18" cy="21" r="1" />
              </svg>

              <span>Pedidos</span>
            </button>
          </div>
        )}

        {/* Conteúdo do Cardápio */}
        {paginaAtual === "/cardapio" && (
          <>
            {!pedidosAberto && avisoPedido && <p role="status" className="mb-4 rounded-lg border border-hover bg-destaque p-3">{avisoPedido}</p>}
            <h1 className="mb-6 font-header text-2xl font-bold text-header">
              {categoriaAtual === "bebidas"
                ? "Bebidas"
                : categoriaAtual === "comidas"
                  ? "Comidas"
                  : "Cardápio"}
            </h1>

            {categoriaAtual === "bebidas" && (
              <Bebidas
                onAdicionarItem={adicionarItemPedido}
                itemEmEdicao={itemEmEdicao?.categoria?.tipo_categoria === "BEBIDA" ? itemEmEdicao : null}
                onAtualizarItem={atualizarItemPedido}
                onCancelarEdicao={() => setItemEmEdicao(null)}
              />
            )}

            {categoriaAtual === "comidas" && (
              <Comidas
                onAdicionarItem={adicionarItemPedido}
                itemEmEdicao={itemEmEdicao?.categoria?.tipo_categoria === "PRATO" ? itemEmEdicao : null}
                onAtualizarItem={atualizarItemPedido}
                onCancelarEdicao={() => setItemEmEdicao(null)}
              />
            )}
          </>
        )}

        {paginaAtual === "/promocoes" && (
          <PromocoesCliente
            onAdicionarItem={adicionarItemPedido}
            itemEmEdicao={itemEmEdicao}
            onAtualizarItem={atualizarItemPedido}
            onCancelarEdicao={() => setItemEmEdicao(null)}
          />
        )}

        {paginaAtual === "/comanda" && (
          <Comanda itens={itensComanda} erro={erroComanda} />
        )}

        {/* Painel lateral de Pedidos */}
        {(paginaAtual === "/cardapio" || paginaAtual === "/promocoes") && (
          <Pedidos
            aberto={pedidosAberto}
            onFechar={() => setPedidosAberto(false)}
            itens={itensPedido}
            onRemoverItem={removerItemPedido}
            onEditarItem={editarItemPedido}
            onSelecionarSugestao={(sugestao) => {
              setPedidosAberto(false);
              setSugestaoSelecionada(sugestao);
            }}
            onEnviar={enviarPedido}
            enviando={enviandoPedido}
            atualizando={atualizandoPedido}
            erro={erroPedido}
            aviso={avisoPedido}
            onAtualizar={abrirPedidos}
          />
        )}
          
          {sugestaoSelecionada && (
          <ModalProduto
            key={sugestaoSelecionada.id}
            produto={sugestaoSelecionada}
            onFechar={() => setSugestaoSelecionada(null)}
            onAdicionar={(itemComQuantidadeEObs) => {
              adicionarItemPedido(itemComQuantidadeEObs);
              setSugestaoSelecionada(null);
              setPedidosAberto(true);
            }}
          />
        )}

      </main>


    </div>
  );

}

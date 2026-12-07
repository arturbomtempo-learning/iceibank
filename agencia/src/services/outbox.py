import threading
import time

INTERVALO_OUTBOX_SEGUNDOS = 5


class Outbox:
    def __init__(self, id_agencia, relogio, registro, estado, eventos_nuvem):
        self.id_agencia = id_agencia
        self.relogio = relogio
        self.registro = registro
        self.estado = estado
        self.eventos_nuvem = eventos_nuvem
        self._publicando = set()
        self._falhas_avisadas = set()

    @property
    def ativo(self):
        return self.eventos_nuvem.ativo

    def registrar(self, coordenacao):
        if not self.ativo:
            return

        coordenacao["evento"] = self.eventos_nuvem.montar_evento(coordenacao)
        coordenacao["eventoPublicado"] = False

    def publicar_agora(self, coordenacao):
        if not self.ativo or "evento" not in coordenacao:
            return

        threading.Thread(
            target=self._publicar,
            args=(coordenacao, "NUVEM_EVENTO_PUBLICADO"),
            daemon=True,
        ).start()

    def pendentes(self):
        with self.estado.lock:
            return [
                c
                for c in self.estado.coordenacoes.values()
                if "evento" in c and not c.get("eventoPublicado")
            ]

    def publicar_pendentes(self):
        for coordenacao in self.pendentes():
            self._publicar(coordenacao, "NUVEM_EVENTO_REPUBLICADO")

    def _publicar(self, coordenacao, tipo_sucesso):
        tx_id = coordenacao["txId"]

        with self.estado.lock:
            if tx_id in self._publicando or coordenacao.get("eventoPublicado"):
                return
            self._publicando.add(tx_id)

        try:
            self.eventos_nuvem.publicar(coordenacao["evento"])
        except Exception as erro:
            if tx_id not in self._falhas_avisadas:
                self._falhas_avisadas.add(tx_id)
                self.registro.registrar(
                    "NUVEM_PUBLICACAO_FALHOU",
                    self.relogio.evento_local(),
                    {"txId": tx_id, "erro": type(erro).__name__},
                )
            return
        finally:
            with self.estado.lock:
                self._publicando.discard(tx_id)

        with self.estado.lock:
            coordenacao["eventoPublicado"] = True
            self.estado.salvar()

        self._falhas_avisadas.discard(tx_id)
        self.registro.registrar(
            tipo_sucesso,
            self.relogio.evento_local(),
            {"txId": tx_id, "resultado": coordenacao["evento"]["resultado"]},
        )

    def _executar(self, intervalo_segundos):
        while True:
            time.sleep(intervalo_segundos)

            try:
                self.publicar_pendentes()
            except Exception as erro:
                print(f"[outbox] falha ao publicar eventos pendentes: {erro!r}", flush=True)

    def iniciar(self, intervalo_segundos=INTERVALO_OUTBOX_SEGUNDOS):
        if not self.ativo:
            return

        threading.Thread(
            target=self._executar,
            args=(intervalo_segundos,),
            name=f"outbox-agencia-{self.id_agencia}",
            daemon=True,
        ).start()

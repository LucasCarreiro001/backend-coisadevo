import os
from fastapi import FastAPI, Depends, HTTPException, APIRouter, status
from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base
from models import Produtos, Usuarios, Etiquetas
from typing import List, Optional
from pydantic import BaseModel
from schemas import (
    ProdutosSchema, UsuariosSchema, LoginSchema, ValidadeCalculadaSchemas, 
    EtiquetaConteudoSchemas, EtiquetaGerarSchemas, CriarUsuarioSchema, 
    CriarProdutosSchemas, EtiquetaHistorico
)
from fastapi.security import OAuth2PasswordRequestForm
from datetime import datetime, date
from calculo_validade import calcular_validade
from auth import hash_password, criar_token, verify_password, usuario_atual, exigir_cargo_admin
from fastapi.middleware.cors import CORSMiddleware
from impressora import gerar_codigo_epl2, imprimir_etiqueta_epl2

# Cria as tabelas no banco de dados automaticamente no startup
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Sistema de Etiquetas Cafeteria")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def raiz():
    return {"message": "API de Impressão de Etiquetas"}

@app.get("/produtos", response_model=List[ProdutosSchema])
def listar_produtos(db: Session = Depends(get_db), usuario: dict = Depends(usuario_atual)):
    return db.query(Produtos).filter(Produtos.ativo == True).all()

@app.get("/usuarios", response_model=List[UsuariosSchema])
def listar_usuarios(db: Session = Depends(get_db), usuario: dict = Depends(exigir_cargo_admin)):
    return db.query(Usuarios).all()

@app.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: Session = Depends(get_db)
):
    usuario = db.query(Usuarios).filter(Usuarios.email == form_data.username).first()
    
    if not usuario or not verify_password(form_data.password, usuario.senha_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = criar_token(dados={"sub": usuario.email, "cargo": usuario.cargo})    
    return {
        "access_token": access_token, 
        "token_type": "bearer"
    }

@app.post('/admin/create-user', response_model=UsuariosSchema)
def criar_usuario_admin(
    dados: CriarUsuarioSchema,
    db: Session = Depends(get_db)
):
    if db.query(Usuarios).filter(Usuarios.email == dados.email).first():
        raise HTTPException(status_code=400, detail="E-mail já cadastrado")

    novo_usuario = Usuarios(
        nome=dados.nome,
        email=dados.email,
        senha_hash=hash_password(dados.senha),
        cargo=dados.cargo
    )
    db.add(novo_usuario)
    db.commit()
    db.refresh(novo_usuario)
    return novo_usuario

@app.post('/usuarios', response_model=UsuariosSchema)
def criar_usuario(
    dados: CriarUsuarioSchema, 
    db: Session = Depends(get_db), 
    usuario: dict = Depends(exigir_cargo_admin)
):
    novo_usuario = Usuarios(
        nome=dados.nome,
        email=dados.email,
        senha_hash=hash_password(dados.senha),
        cargo=dados.cargo
    )
    db.add(novo_usuario)
    db.commit()
    db.refresh(novo_usuario)
    return novo_usuario

@app.post('/produtos', response_model=CriarProdutosSchemas)
def criar_produto(
    dados: CriarProdutosSchemas, 
    db: Session = Depends(get_db), 
    usuario: dict = Depends(usuario_atual)
):
    novo_produto = Produtos(
        nome=dados.nome,
        validade_valor=dados.validade_valor,
        validade_unidade=dados.validade_unidade,
        validade_referencia=dados.validade_referencia,
        armazenamento=dados.armazenamento,
        categoria=dados.categoria
    )
    db.add(novo_produto)
    db.commit()
    db.refresh(novo_produto)
    return novo_produto

@app.get('/produtos/buscar', response_model=List[ProdutosSchema])
def buscar_produtos(nome: str, db: Session = Depends(get_db), usuario: dict = Depends(usuario_atual)):
    return db.query(Produtos).filter(Produtos.ativo == True, Produtos.nome.ilike(f"%{nome}%")).all()

@app.put('/produtos/{produto_id}', response_model=ProdutosSchema)
def editar_produto(
    produto_id: int, 
    dados: CriarProdutosSchemas, 
    db: Session = Depends(get_db), 
    usuario: dict = Depends(usuario_atual)
):
    produto = db.query(Produtos).filter(Produtos.id == produto_id).first()

    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    produto.nome = dados.nome
    produto.validade_valor = dados.validade_valor
    produto.validade_unidade = dados.validade_unidade
    produto.validade_referencia = dados.validade_referencia
    produto.armazenamento = dados.armazenamento
    produto.categoria = dados.categoria

    db.commit()
    db.refresh(produto)
    return produto

@app.delete('/produtos/{produto_id}')
def desativar_produto(produto_id: int, db: Session = Depends(get_db), usuario: dict = Depends(exigir_cargo_admin)):
    produto = db.query(Produtos).filter(Produtos.id == produto_id).first()

    if not produto:
        raise HTTPException(status_code=404, detail='Produto não encontrado')

    produto.ativo = False
    db.commit()
    return {'mensagem': f'{produto.nome} desativado com sucesso'}

@app.get("/produtos/{produto_id}/validade", response_model=ValidadeCalculadaSchemas)
def consultar_validade(produto_id: int, db: Session = Depends(get_db), usuario: dict = Depends(usuario_atual)):
    produto = db.query(Produtos).filter(Produtos.id == produto_id, Produtos.ativo == True).first()
    if not produto:
        raise HTTPException(status_code=404, detail='Produto não encontrado')

    agora = datetime.now()
    validade = calcular_validade(produto, agora)

    return ValidadeCalculadaSchemas(
        produto_id=produto.id,
        nome=produto.nome,
        manipulado_em=agora,
        validade=validade,
        armazenamento=produto.armazenamento
    )

@app.post("/etiquetas/gerar", response_model=EtiquetaConteudoSchemas)
def gerar_etiqueta(
    dados: EtiquetaGerarSchemas, 
    db: Session = Depends(get_db), 
    usuario: dict = Depends(usuario_atual)
):
    produto = db.query(Produtos).filter(Produtos.id == dados.produto_id, Produtos.ativo == True).first()
    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    usuario_logado = db.query(Usuarios).filter(Usuarios.email == usuario['sub']).first()
    agora = datetime.now()
    validade = calcular_validade(produto, agora)

    nova_etiqueta = Etiquetas(
        produto_id=produto.id,
        user_id=usuario_logado.id if usuario_logado else 1,
        data_hora_criacao=agora,
        data_hora_validade=validade,
        armazenamento=produto.armazenamento,
        qnt_etiquetas=dados.quantidade
    )
    db.add(nova_etiqueta)
    db.commit()

    epl_code = gerar_codigo_epl2(
        produto_nome=produto.nome,
        manipulado_por=usuario_logado.nome if usuario_logado else "Sistema",
        manipulado_em=agora,
        validade=validade,
        armazenamento=produto.armazenamento,
        quantidade=dados.quantidade
    )

    imprimir_etiqueta_epl2(epl_code, nome_impressora="ELGIN L42PRO FULL")

    return EtiquetaConteudoSchemas(
        produto_nome=produto.nome,
        manipulado_por=usuario_logado.nome if usuario_logado else "Sistema",
        manipulado_em=agora,
        validade=validade,
        armazenamento=produto.armazenamento,
        quantidade=dados.quantidade
    )

@app.get("/etiquetas", response_model=List[EtiquetaHistorico])
def listar_historico(
    produto_id: Optional[int] = None,
    data_inicio: Optional[date] = None,
    data_fim: Optional[date] = None,
    db: Session = Depends(get_db),
    usuario: dict = Depends(usuario_atual)
):
    query = db.query(Etiquetas)

    if produto_id is not None:
        query = query.filter(Etiquetas.produto_id == produto_id)

    if data_inicio is not None:
        query = query.filter(Etiquetas.data_hora_criacao >= data_inicio)

    if data_fim is not None:
        query = query.filter(Etiquetas.data_hora_criacao <= data_fim)

    etiquetas = query.order_by(Etiquetas.data_hora_criacao.desc()).all()

    resultado = []
    for e in etiquetas:
        resultado.append(EtiquetaHistorico(
            id=e.id,
            produto_nome=e.produto.nome if e.produto else "Produto Desconhecido",
            manipulado_por=e.usuario.nome if e.usuario else "Sistema",
            manipulado_em=e.data_hora_criacao,
            validade=e.data_hora_validade,
            armazenamento=e.armazenamento,
            quantidade=e.qnt_etiquetas
        ))

    return resultado

@app.get('/produtos/categoria/{categoria}', response_model=List[ProdutosSchema])
def categoria_produtos(categoria: str, db: Session = Depends(get_db), usuario: dict = Depends(usuario_atual)):
    return db.query(Produtos).filter(Produtos.categoria == categoria, Produtos.ativo == True).all()

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)


@app.get("/setup-inicial")
def setup_inicial(chave: str):
    chave_esperada = os.getenv("SETUP_KEY")
    if not chave_esperada or chave != chave_esperada:
        raise HTTPException(status_code=403, detail="Chave inválida")

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        admin_existe = db.query(Usuarios).filter(Usuarios.email == "admin@coisadevo.com").first()
        if not admin_existe:
            novo_admin = Usuarios(
                nome="Lucas",
                email="admin@coisadevo.com",
                senha_hash=hash_senha("TROQUE_ESSA_SENHA"),
                cargo="admin"
            )
            db.add(novo_admin)
            db.commit()
            return {"status": "Tabelas criadas e admin criado com sucesso"}
        else:
            return {"status": "Tabelas já existiam, admin já existia"}
    finally:
        db.close()
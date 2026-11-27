#pragma once
#include "Physics/VerletIntegrator.hpp"
#include "History/StateHistory.hpp"
#include "Analysis/GraphMetrics.hpp"
#include <chrono>
#include <string>
namespace snl {
enum class Tool { Select, Add, Connect, Delete };
class SimulationController {
    std::uint64_t nextId_=1;
    std::optional<std::uint64_t> source_,dragged_;
    Vec2 grabOffset_;
    FixedStepClock clock_;
    StateHistory history_;
    GraphMetrics metrics_;
    void record(std::string operation){
        history_.commit(graph,params,nextId_,std::move(operation));
        metrics_=calculateMetrics(graph);
    }
    void restore(){
        const auto& state=history_.current();
        graph=state.graph;params=state.parameters;nextId_=state.nextId;
        selected.reset();selectedEdge.reset();source_.reset();endDrag();clock_.reset();
        metrics_=calculateMetrics(graph);message="Estado restaurado: "+state.operation;
    }
public:
    using EdgeSelection=std::pair<std::uint64_t,std::uint64_t>;
    QuantumGraph graph;
    PhysicsParameters params;
    Tool tool=Tool::Select;
    bool paused=false,showPanel=true;
    double physicsMilliseconds=0;
    std::optional<std::uint64_t> selected;
    std::optional<EdgeSelection> selectedEdge;
    std::string message="Selecciona o arrastra un vertice.";
    SimulationController(){history_.reset(graph,params,nextId_);}
    const StateHistory& history()const{return history_;}
    const GraphMetrics& metrics()const{return metrics_;}
    std::optional<std::uint64_t> connectionSource()const{return source_;}
    void setTool(Tool value){tool=value;source_.reset();endDrag();}
    void loadGrid(unsigned rows=4,unsigned columns=5){
        QuantumGraph fresh;std::uint64_t next=1;
        for(unsigned row=0;row<rows;++row)for(unsigned col=0;col<columns;++col)
            fresh.addVertex(next++,{(double(col)-(columns-1)/2.0)*90+(row%2)*45,(double(row)-(rows-1)/2.0)*78});
        const auto ids=fresh.ids();
        for(std::size_t i=0;i<ids.size();++i)for(std::size_t j=i+1;j<ids.size();++j)
            if(length(fresh.findVertex(ids[i])->position-fresh.findVertex(ids[j])->position)<100)
                fresh.addEdge(ids[i],ids[j],0.5,params.restLength,1);
        graph=std::move(fresh);nextId_=next;selected.reset();selectedEdge.reset();source_.reset();endDrag();clock_.reset();
        record("Cargar red de "+std::to_string(graph.size())+" vertices");message=history_.current().operation;
    }
    std::optional<std::uint64_t> hit(Vec2 p,double radius=18)const{
        std::optional<std::uint64_t> result;
        graph.forEachVertex([&](const QuantumVertex& v){const double d=length(v.position-p);if(d<radius){radius=d;result=v.id;}});
        return result;
    }
    std::optional<EdgeSelection> edgeAt(Vec2 p,double radius=10)const{
        std::optional<EdgeSelection> result;
        graph.forEachVertex([&](const QuantumVertex& a){for(const auto& e:a.edges){
            if(a.id>=e.targetId)continue;
            const auto& b=*graph.findVertex(e.targetId);
            const Vec2 delta=b.position-a.position,relative=p-a.position;
            const double square=delta.x*delta.x+delta.y*delta.y;
            const double t=square?std::clamp((relative.x*delta.x+relative.y*delta.y)/square,0.0,1.0):0;
            const double distance=length(p-(a.position+delta*t));
            if(distance<radius){radius=distance;result=EdgeSelection{a.id,b.id};}
        }});
        return result;
    }
    bool addVertex(Vec2 p){
        if(graph.size()>=500){message="Limite visual: 500 vertices.";return false;}
        while(graph.contains(nextId_))++nextId_;
        const auto id=nextId_;graph.addVertex(id,p);++nextId_;
        selected=id;selectedEdge.reset();source_.reset();
        record("Agregar vertice "+std::to_string(id));message=history_.current().operation;return true;
    }
    bool connect(std::uint64_t a,std::uint64_t b){
        if(!graph.addEdge(a,b,0.5,params.restLength,1)){message="Conexion rechazada: lazo, duplicado o extremo ausente.";return false;}
        selectedEdge=EdgeSelection{a,b};record("Conectar "+std::to_string(a)+" - "+std::to_string(b));message=history_.current().operation;return true;
    }
    void pointerDown(Vec2 p){
        const auto id=hit(p);endDrag();
        if(tool==Tool::Add){addVertex(p);return;}
        if(tool==Tool::Delete){if(id){selected=id;selectedEdge.reset();removeSelected();}else removeEdgeAt(p);return;}
        selected=id;selectedEdge.reset();
        if(tool==Tool::Connect){
            if(!id)return;
            if(!source_){source_=id;message="Selecciona el destino.";}
            else{connect(*source_,*id);source_.reset();}
            return;
        }
        if(id){dragged_=id;auto& v=*graph.findVertex(*id);grabOffset_=v.position-p;v.velocity={};}
        else{selectedEdge=edgeAt(p);if(selectedEdge)message="Arista seleccionada: Delete elimina, F refina.";}
    }
    void pointerMove(Vec2 p){if(dragged_){auto* v=graph.findVertex(*dragged_);if(v){v->position=p+grabOffset_;v->previousPosition=v->position;v->velocity={};}}}
    void endDrag(){dragged_.reset();}
    bool removeSelected(){
        if(selected&&graph.contains(*selected)){
            const auto id=*selected;graph.removeVertex(id);
            selected.reset();selectedEdge.reset();source_.reset();endDrag();
            record("Eliminar vertice "+std::to_string(id));message=history_.current().operation;return true;
        }
        if(selectedEdge){const auto e=*selectedEdge;return removeEdge(e.first,e.second);}
        return false;
    }
    bool removeEdge(std::uint64_t a,std::uint64_t b){
        if(!graph.removeEdge(a,b))return false;
        selectedEdge.reset();source_.reset();
        record("Eliminar arista "+std::to_string(a)+" - "+std::to_string(b));message=history_.current().operation;return true;
    }
    bool removeEdgeAt(Vec2 p){const auto edge=edgeAt(p);return edge&&removeEdge(edge->first,edge->second);}
    bool refineSelected(){
        auto edge=selectedEdge;
        if(!edge&&selected){const auto* v=graph.findVertex(*selected);if(v&&!v->edges.empty())edge=EdgeSelection{v->id,v->edges.begin()->targetId};}
        if(!edge){message="Selecciona una arista o un vertice conectado para refinar.";return false;}
        if(graph.size()>=500){message="Limite visual: 500 vertices.";return false;}
        while(graph.contains(nextId_))++nextId_;
        const auto before=calculateMetrics(graph);
        if(!graph.refineEdge(edge->first,edge->second,nextId_))return false;
        selected=nextId_++;selectedEdge.reset();source_.reset();endDrag();
        const auto after=calculateMetrics(graph);
        if(before.euler!=after.euler||before.beta0!=after.beta0||before.beta1!=after.beta1)throw std::logic_error("Refinement invariant failure");
        record("Refinar arista "+std::to_string(edge->first)+" - "+std::to_string(edge->second));
        message="Refinamiento: +1 vertice, +1 arista; Euler y ciclos conservados.";return true;
    }
    bool undo(){if(!history_.undo())return false;restore();return true;}
    bool redo(){if(!history_.redo())return false;restore();return true;}
    void togglePin(){if(selected){auto* v=graph.findVertex(*selected);if(v){v->pinned=!v->pinned;v->velocity={};message=v->pinned?"Vertice fijado.":"Vertice liberado.";}}}
    void togglePause(){paused=!paused;clock_.reset();}
    void setRestLength(double value){
        if(!std::isfinite(value)||value<10||value>300)throw std::invalid_argument("Rest length must be 10..300");
        const double ratio=value/params.restLength;
        graph.forEachVertex([&](QuantumVertex& v){for(auto& e:v.edges)e.restLength*=ratio;});params.restLength=value;
    }
    void resetPositions(){
        const auto ids=graph.ids();const double radius=std::max(120.0,double(ids.size())*8.0);
        for(std::size_t i=0;i<ids.size();++i){auto& v=*graph.findVertex(ids[i]);const double angle=6.283185307179586*i/ids.size();v.position={radius*std::cos(angle),radius*std::sin(angle)};v.previousPosition=v.position;v.velocity={};v.acceleration={};v.force={};}
        endDrag();clock_.reset();message="Posiciones reiniciadas; se conserva la topologia y las fijaciones.";
    }
    unsigned update(double elapsed){
        const auto start=std::chrono::steady_clock::now();
        const auto count=clock_.advance(elapsed,paused,[&]{VerletIntegrator::step(graph,params,PhysicsParameters::timeStep,dragged_);});
        physicsMilliseconds=count?std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count()/count:0;
        return count;
    }
};
}

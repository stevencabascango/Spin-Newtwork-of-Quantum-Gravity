#pragma once
#include "DataStructures/DoublyLinkedList.hpp"
#include "TopologicalState.hpp"
namespace snl {
class StateHistory {
    DoublyLinkedList<TopologicalState> states_;
    std::size_t nextStep_=0;
public:
    static constexpr std::size_t MAX_HISTORY=100;
    void reset(const QuantumGraph& graph,const PhysicsParameters& p,std::uint64_t nextId,std::string operation="Estado inicial"){
        StateHistory fresh;fresh.commit(graph,p,nextId,std::move(operation));*this=std::move(fresh);
    }
    void commit(const QuantumGraph& graph,const PhysicsParameters& p,std::uint64_t nextId,std::string operation){
        TopologicalState state{nextStep_,graph,p,nextId,std::move(operation)};
        states_.appendAfterCurrent(std::move(state));++nextStep_;
        if(states_.size()>MAX_HISTORY)states_.popFront();
    }
    bool undo(){return states_.previous();}
    bool redo(){return states_.next();}
    bool canUndo()const{return states_.canPrevious();}
    bool canRedo()const{return states_.canNext();}
    const TopologicalState& current()const{return states_.current();}
    std::size_t size()const noexcept{return states_.size();}
    std::size_t position()const noexcept{return states_.empty()?0:states_.currentIndex()+1;}
};
}

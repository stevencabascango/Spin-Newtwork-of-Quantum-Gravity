#include "Application/SimulationController.hpp"
#include <iostream>
#include <stdexcept>
#include <type_traits>
#define CHECK(x) do {if(!(x))throw std::runtime_error("Failed: " #x);}while(false)
using namespace snl;
int main(){
    static_assert(std::is_nothrow_move_constructible<HashTable<int,int>>::value);
    static_assert(std::is_nothrow_move_assignable<HashTable<int,int>>::value);
    static_assert(std::is_nothrow_move_constructible<QuantumGraph>::value);
    SimulationController s;s.paused=true;
    for(int i=0;i<20;++i)CHECK(s.addVertex({double(i)*50,0}));
    CHECK(s.history().size()==21);CHECK(s.history().position()==21);
    CHECK(s.graph.findVertex(1)!=s.history().current().graph.findVertex(1));
    for(int i=0;i<20;++i)CHECK(s.undo());
    CHECK(s.graph.size()==0);CHECK(!s.undo());
    for(int i=0;i<20;++i)CHECK(s.redo());
    CHECK(s.graph.size()==20);CHECK(!s.redo());
    CHECK(s.connect(1,2));
    const auto historySize=s.history().size();
    CHECK(!s.connect(1,1));CHECK(!s.connect(1,2));CHECK(!s.connect(1,99));CHECK(s.history().size()==historySize);
    auto copy=s.graph;CHECK(copy.findVertex(1)!=s.graph.findVertex(1));
    CHECK(&*copy.findVertex(1)->edges.begin()!=&*s.graph.findVertex(1)->edges.begin());
    copy.findVertex(1)->position.x=999;copy.removeVertex(2);CHECK(s.graph.contains(2));CHECK(s.graph.findVertex(1)->position.x!=999);
    s.selected=1;s.togglePin();s.params.repulsion=25000;s.setRestLength(120);CHECK(s.addVertex({500,200}));
    const auto snapshotPosition=s.history().current().graph.findVertex(1)->position;
    const auto count=s.history().size();s.togglePin();s.setTool(Tool::Select);s.pointerDown(snapshotPosition);s.pointerMove(snapshotPosition+Vec2{30,20});s.endDrag();s.resetPositions();s.update(.01);CHECK(s.history().size()==count);
    CHECK(s.undo());CHECK(s.redo());CHECK(s.graph.findVertex(1)->pinned);CHECK(s.params.repulsion==25000);CHECK(s.params.restLength==120);
    CHECK(length(s.graph.findVertex(1)->position-snapshotPosition)==0);
    CHECK(s.undo());const auto position=s.history().position();CHECK(s.addVertex({100,100}));CHECK(!s.history().canRedo());CHECK(s.history().size()==position+1);
    for(int i=0;i<150;++i)CHECK(s.addVertex({double(i),100}));
    CHECK(s.history().size()==100);CHECK(s.history().position()==100);
    for(int i=0;i<99;++i){CHECK(s.undo());}CHECK(!s.undo());
    for(int i=0;i<99;++i){CHECK(s.redo());}CHECK(!s.redo());
    StateHistory independent=s.history();CHECK(independent.undo());CHECK(s.history().position()==100);
    HashTable<int,int> hash;hash.insert(1,2);auto moved=std::move(hash);CHECK(!hash.find(1));CHECK(!hash.remove(1));CHECK(hash.loadFactor()==0);CHECK(hash.insert(9,18));CHECK(*moved.find(1)==2);
    HashTable<int,int> assigned;assigned.insert(5,10);assigned=std::move(moved);CHECK(assigned.contains(1));CHECK(moved.insert(7,14));
    std::cout<<"PASS: independent graph/adjacency copies, noexcept moves, 20 undo/redo, snapshot parameters/pinning/positions, topology-only policy, future truncation and 100-state cap.\n";
}

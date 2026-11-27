#include "Application/SimulationController.hpp"
#include <iostream>
#include <stdexcept>
#define CHECK(x) do {if(!(x))throw std::runtime_error("Failed: " #x);}while(false)
using namespace snl;
int main(){
    SimulationController s;s.loadGrid();s.paused=true;
    const auto initial=s.metrics();const auto oldHistory=s.history().size();
    const auto* a=s.graph.findVertex(1);const auto bId=a->edges.begin()->targetId;
    const auto midpoint=(a->position+s.graph.findVertex(bId)->position)/2;
    s.setTool(Tool::Select);s.pointerDown(midpoint);s.endDrag();CHECK(s.selectedEdge);CHECK(!s.selected);
    CHECK(s.refineSelected());CHECK(s.metrics().vertices==initial.vertices+1);CHECK(s.metrics().edges==initial.edges+1);
    CHECK(s.metrics().euler==initial.euler);CHECK(s.metrics().beta1==initial.beta1);CHECK(s.history().size()==oldHistory+1);
    CHECK(s.undo());CHECK(s.graph.size()==initial.vertices);CHECK(s.graph.hasEdge(1,bId));CHECK(s.redo());CHECK(s.graph.size()==initial.vertices+1);
    CHECK(s.history().current().operation.find("Refinar")!=std::string::npos);
    const auto fixedState=s.history().size();s.togglePause();for(int i=0;i<240;++i)s.update(1.0/60);CHECK(s.history().size()==fixedState);CHECK(validateGraph(s.graph));
    s.togglePause();s.selected=21;s.togglePin();CHECK(s.graph.findVertex(21)->pinned);
    CHECK(s.removeSelected());CHECK(!s.graph.contains(21));CHECK(s.undo());CHECK(s.graph.contains(21));
    CHECK(s.addVertex({500,100}));CHECK(!s.history().canRedo());CHECK(validateGraph(s.graph));
    s.selected.reset();s.selectedEdge.reset();CHECK(!s.refineSelected());
    std::cout<<"PASS: final workflow: load, select edge, refine, invariants, undo/redo, physics without snapshots, pin, incident deletion and new history branch.\n";
}

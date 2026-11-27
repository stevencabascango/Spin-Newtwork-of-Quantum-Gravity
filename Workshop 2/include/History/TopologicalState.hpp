#pragma once
#include "Core/QuantumGraph.hpp"
#include "Physics/PhysicsParameters.hpp"
#include <string>
namespace snl {
struct TopologicalState {
    std::size_t step=0;
    QuantumGraph graph;
    PhysicsParameters parameters;
    std::uint64_t nextId=1;
    std::string operation;
};
}
